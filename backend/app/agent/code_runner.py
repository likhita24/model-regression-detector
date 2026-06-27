import subprocess
import sys
import textwrap
from app.models.schemas import Problem, TestCase


TIMEOUT_SECONDS = 10

# Modules the generated code is not allowed to import
BANNED_IMPORTS = {"os", "subprocess", "sys", "shutil", "socket", "requests", "urllib"}


def _check_banned_imports(code: str) -> str | None:
    for banned in BANNED_IMPORTS:
        if f"import {banned}" in code or f"from {banned}" in code:
            return f"Use of '{banned}' module is not allowed."
    return None


def run_code_against_tests(code: str, problem: Problem) -> tuple[int, int, str]:
    """
    Execute generated code against all test cases in a subprocess.
    Returns (passed, total, output_log).
    """
    ban_error = _check_banned_imports(code)
    if ban_error:
        return 0, len(problem.test_cases), f"Security check failed: {ban_error}"

    passed = 0
    logs: list[str] = []

    for tc in problem.test_cases:
        result = _run_single_test(code, tc)
        if result["passed"]:
            passed += 1
            logs.append(f"✓ {tc.input} → {result['actual']}")
        else:
            logs.append(
                f"✗ {tc.input}\n"
                f"  expected: {tc.expected_output}\n"
                f"  got:      {result['actual']}\n"
                f"  error:    {result['error'] or ''}"
            )

    return passed, len(problem.test_cases), "\n".join(logs)


def _run_single_test(code: str, tc: TestCase) -> dict:
    script = textwrap.dedent(f"""
{code}

try:
    result = {tc.input}
    print(repr(result))
except Exception as e:
    print(f"ERROR: {{e}}")
""")
    try:
        proc = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
        )
        actual = proc.stdout.strip()
        stderr = proc.stderr.strip()

        if actual.startswith("ERROR:") or (not actual and stderr):
            return {"passed": False, "actual": actual or stderr, "error": stderr}

        # Normalize comparison: strip quotes, whitespace
        if actual == tc.expected_output or actual == repr(eval(tc.expected_output)):
            return {"passed": True, "actual": actual, "error": None}

        # Try eval-based comparison for list/dict outputs
        try:
            if eval(actual) == eval(tc.expected_output):
                return {"passed": True, "actual": actual, "error": None}
        except Exception:
            pass

        return {"passed": False, "actual": actual, "error": stderr or None}

    except subprocess.TimeoutExpired:
        return {"passed": False, "actual": "TIMEOUT", "error": f"Exceeded {TIMEOUT_SECONDS}s"}
    except Exception as e:
        return {"passed": False, "actual": "RUNNER_ERROR", "error": str(e)}

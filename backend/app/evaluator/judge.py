"""
LLM-as-judge: scores final code on correctness and code quality (0–10 each).
Uses Claude Sonnet as the judge regardless of which model generated the code.
"""
import json
import re
from langchain_anthropic import ChatAnthropic
from app.config import settings
from app.models.schemas import Problem


JUDGE_PROMPT = """\
You are an expert code reviewer evaluating a Python solution to a coding problem.

Problem: {title}
Description: {description}

Submitted solution:
```python
{code}
```

Test results: {passed}/{total} test cases passed.

Rate the solution on two dimensions (0–10 each):

1. correctness_score: Does the solution correctly solve the problem?
   - 10: Perfect, all edge cases handled
   - 7-9: Mostly correct, minor issues
   - 4-6: Partially correct, logic errors
   - 1-3: Mostly wrong approach
   - 0: Completely wrong or no attempt

2. code_quality_score: Is the code well-written?
   - 10: Clean, efficient, Pythonic, good naming
   - 7-9: Good quality, minor style issues
   - 4-6: Works but messy or inefficient
   - 1-3: Poor quality, hard to read
   - 0: Unreadable or broken

Respond with JSON only:
{{"correctness_score": <0-10>, "code_quality_score": <0-10>, "reasoning": "<one sentence>"}}
"""


async def judge_solution(
    problem: Problem,
    code: str | None,
    passed: int,
    total: int,
) -> tuple[float, float, str]:
    """
    Returns (correctness_score, code_quality_score, reasoning).
    Falls back to 0.0 scores if code is missing or judge fails.
    """
    if not code or not code.strip():
        return 0.0, 0.0, "No code was generated."

    llm = ChatAnthropic(model=settings.judge_model, temperature=0, max_tokens=256)

    prompt = JUDGE_PROMPT.format(
        title=problem.title,
        description=problem.description,
        code=code,
        passed=passed,
        total=total,
    )

    try:
        response = await llm.ainvoke(prompt)
        content = response.content if isinstance(response.content, str) else ""
        data = _parse_judge_response(content)
        return (
            float(data.get("correctness_score", 0)),
            float(data.get("code_quality_score", 0)),
            data.get("reasoning", ""),
        )
    except Exception as e:
        return 0.0, 0.0, f"Judge failed: {e}"


def _parse_judge_response(content: str) -> dict:
    # Try direct JSON parse
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass
    # Try extracting JSON block
    match = re.search(r"\{.*?\}", content, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    return {}

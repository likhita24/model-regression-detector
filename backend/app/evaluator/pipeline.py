"""
Eval pipeline: runs the coding agent on every problem, scores each result,
aggregates into a run summary, and persists to DB.
"""
from app.agent.code_runner import run_code_against_tests
from app.agent.coding_agent import run_coding_agent
from app.evaluator.judge import judge_solution
from app.models.schemas import AgentTurn, Problem, ProblemResult, RunConfig


async def evaluate_problem(config: RunConfig, problem: Problem) -> ProblemResult:
    """Run agent on one problem, score the result, return ProblemResult."""
    try:
        agent_output = await run_coding_agent(config, problem)
    except Exception as e:
        return ProblemResult(
            problem_id=problem.id,
            problem_title=problem.title,
            difficulty=problem.difficulty,
            final_code=None,
            test_pass_rate=0.0,
            correctness_score=0.0,
            code_quality_score=0.0,
            turns_taken=0,
            self_corrected=False,
            agent_trace=[],
            error=str(e),
        )

    final_code = agent_output["final_code"]
    trace: list[AgentTurn] = agent_output["agent_trace"]
    turns_taken: int = agent_output["turns_taken"]

    # Run final code against test cases
    passed, total, _ = run_code_against_tests(final_code or "", problem)
    test_pass_rate = passed / total if total > 0 else 0.0

    # LLM-as-judge scoring
    correctness, quality, reasoning = await judge_solution(
        problem, final_code, passed, total
    )

    # Self-correction: agent had an error on turn 1 but recovered
    self_corrected = False
    if len(trace) > 1:
        first_passed = trace[0].passed_tests or 0
        last_passed = passed
        self_corrected = first_passed < total and last_passed > first_passed

    return ProblemResult(
        problem_id=problem.id,
        problem_title=problem.title,
        difficulty=problem.difficulty,
        final_code=final_code,
        test_pass_rate=test_pass_rate,
        correctness_score=correctness,
        code_quality_score=quality,
        turns_taken=turns_taken,
        self_corrected=self_corrected,
        agent_trace=trace,
        judge_reasoning=reasoning,
    )


def compute_regression(
    baseline_results: list[ProblemResult],
    candidate_results: list[ProblemResult],
    threshold: float = 0.1,
) -> dict:
    """
    Compare two sets of results. Flag metrics that dropped by more than threshold.
    threshold=0.1 means a 10% relative drop triggers a regression flag.
    """
    def avg(results: list[ProblemResult], attr: str) -> float:
        vals = [getattr(r, attr) for r in results if getattr(r, attr) is not None]
        return sum(vals) / len(vals) if vals else 0.0

    metrics = ["test_pass_rate", "correctness_score", "code_quality_score"]
    diffs = []
    regressed_problems = []

    for metric in metrics:
        b = avg(baseline_results, metric)
        c = avg(candidate_results, metric)
        delta = c - b
        # Normalize threshold against baseline scale
        regressed = b > 0 and (delta / b) < -threshold
        diffs.append({
            "metric": metric,
            "baseline": round(b, 3),
            "candidate": round(c, 3),
            "delta": round(delta, 3),
            "regressed": regressed,
        })

    # Per-problem regression: candidate pass_rate lower than baseline
    baseline_map = {r.problem_id: r for r in baseline_results}
    for cr in candidate_results:
        br = baseline_map.get(cr.problem_id)
        if br and cr.test_pass_rate < br.test_pass_rate:
            regressed_problems.append(cr.problem_id)

    overall_regressed = any(d["regressed"] for d in diffs)

    return {
        "overall_regressed": overall_regressed,
        "metric_diffs": diffs,
        "regressed_problems": regressed_problems,
    }

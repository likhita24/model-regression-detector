from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel


# ── Dataset / Problems ────────────────────────────────────────────────────────

class TestCase(BaseModel):
    input: str
    expected_output: str
    description: Optional[str] = None


class Problem(BaseModel):
    id: str
    title: str
    description: str
    difficulty: Literal["easy", "medium", "hard"]
    function_signature: str
    test_cases: List[TestCase]
    starter_code: Optional[str] = None


# ── Agent trace ───────────────────────────────────────────────────────────────

class AgentTurn(BaseModel):
    turn: int
    code: Optional[str] = None
    stdout: Optional[str] = None
    stderr: Optional[str] = None
    passed_tests: Optional[int] = None
    total_tests: Optional[int] = None


# ── Per-problem result ────────────────────────────────────────────────────────

class ProblemResult(BaseModel):
    problem_id: str
    problem_title: str
    difficulty: str
    final_code: Optional[str] = None
    test_pass_rate: float           # 0.0 – 1.0
    correctness_score: float        # 0 – 10, LLM-as-judge
    code_quality_score: float       # 0 – 10, LLM-as-judge
    turns_taken: int
    self_corrected: bool
    agent_trace: List[AgentTurn]
    judge_reasoning: Optional[str] = None
    error: Optional[str] = None


# ── Run ───────────────────────────────────────────────────────────────────────

class RunConfig(BaseModel):
    model_id: str
    model_provider: Literal["anthropic", "ollama"]
    label: Optional[str] = None


class StartRunRequest(BaseModel):
    config: RunConfig
    problem_ids: Optional[List[str]] = None   # None = run all


class RunSummary(BaseModel):
    id: str
    label: str
    model_id: str
    model_provider: str
    status: Literal["running", "completed", "failed"]
    avg_test_pass_rate: Optional[float] = None
    avg_correctness: Optional[float] = None
    avg_code_quality: Optional[float] = None
    avg_turns: Optional[float] = None
    problems_run: int
    created_at: datetime


class RunDetail(RunSummary):
    results: List[ProblemResult]


# ── Regression ────────────────────────────────────────────────────────────────

class MetricDiff(BaseModel):
    metric: str
    baseline: float
    candidate: float
    delta: float
    regressed: bool


class RegressionReport(BaseModel):
    baseline_run_id: str
    candidate_run_id: str
    baseline_label: str
    candidate_label: str
    overall_regressed: bool
    metric_diffs: List[MetricDiff]
    regressed_problems: List[str]

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.dataset.problems import get_all_problems, get_problem
from app.db.database import AsyncSessionLocal, EvalRun, ProblemResultRecord, get_db, init_db
from app.evaluator.pipeline import compute_regression, evaluate_problem
from app.models.schemas import (
    MetricDiff,
    Problem,
    ProblemResult,
    RegressionReport,
    RunConfig,
    RunDetail,
    RunSummary,
    StartRunRequest,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await init_db()
    except Exception as e:
        logger.error("DB init failed: %s", e)
    yield


app = FastAPI(title="Model Regression Detector API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Background eval task ──────────────────────────────────────────────────────

async def run_eval_task(run_id: str, config: RunConfig, problems: list[Problem]):
    async with AsyncSessionLocal() as db:
        results: list[ProblemResult] = []

        for problem in problems:
            result = await evaluate_problem(config, problem)
            results.append(result)

            # Persist problem result
            record = ProblemResultRecord(
                run_id=run_id,
                problem_id=result.problem_id,
                problem_title=result.problem_title,
                difficulty=result.difficulty,
                final_code=result.final_code,
                test_pass_rate=result.test_pass_rate,
                correctness_score=result.correctness_score,
                code_quality_score=result.code_quality_score,
                turns_taken=result.turns_taken,
                self_corrected=result.self_corrected,
                agent_trace=[t.model_dump() for t in result.agent_trace],
                judge_reasoning=result.judge_reasoning,
                error=result.error,
            )
            db.add(record)
            await db.commit()

        # Compute aggregates
        n = len(results)
        avg = lambda attr: sum(getattr(r, attr) for r in results) / n if n else 0.0

        run = await db.get(EvalRun, run_id)
        if run:
            run.status = "completed"
            run.avg_test_pass_rate = avg("test_pass_rate")
            run.avg_correctness = avg("correctness_score")
            run.avg_code_quality = avg("code_quality_score")
            run.avg_turns = avg("turns_taken")
            run.problems_run = n
            await db.commit()


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok", "judge_model": settings.judge_model}


@app.get("/api/datasets/problems")
async def list_problems():
    return [p.model_dump() for p in get_all_problems()]


@app.post("/api/runs", response_model=RunSummary)
async def start_run(request: StartRunRequest, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    problems = (
        [get_problem(pid) for pid in request.problem_ids if get_problem(pid)]
        if request.problem_ids
        else get_all_problems()
    )
    if not problems:
        raise HTTPException(status_code=400, detail="No valid problems selected")

    label = request.config.label or f"{request.config.model_id} — {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}"

    run = EvalRun(
        label=label,
        model_id=request.config.model_id,
        model_provider=request.config.model_provider,
        status="running",
        problems_run=0,
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    background_tasks.add_task(run_eval_task, str(run.id), request.config, problems)

    return RunSummary(
        id=str(run.id),
        label=label,
        model_id=run.model_id,
        model_provider=run.model_provider,
        status="running",
        problems_run=0,
        created_at=run.created_at,
    )


@app.get("/api/runs", response_model=list[RunSummary])
async def list_runs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(EvalRun).order_by(desc(EvalRun.created_at)).limit(20))
    rows = result.scalars().all()
    return [
        RunSummary(
            id=str(r.id),
            label=r.label or r.model_id,
            model_id=r.model_id,
            model_provider=r.model_provider,
            status=r.status,
            avg_test_pass_rate=r.avg_test_pass_rate,
            avg_correctness=r.avg_correctness,
            avg_code_quality=r.avg_code_quality,
            avg_turns=r.avg_turns,
            problems_run=r.problems_run,
            created_at=r.created_at,
        )
        for r in rows
    ]


@app.get("/api/runs/{run_id}", response_model=RunDetail)
async def get_run(run_id: str, db: AsyncSession = Depends(get_db)):
    run = await db.get(EvalRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    result = await db.execute(
        select(ProblemResultRecord).where(ProblemResultRecord.run_id == run_id)
    )
    records = result.scalars().all()

    results = [
        ProblemResult(
            problem_id=r.problem_id,
            problem_title=r.problem_title,
            difficulty=r.difficulty,
            final_code=r.final_code,
            test_pass_rate=r.test_pass_rate,
            correctness_score=r.correctness_score,
            code_quality_score=r.code_quality_score,
            turns_taken=r.turns_taken,
            self_corrected=r.self_corrected,
            agent_trace=r.agent_trace or [],
            judge_reasoning=r.judge_reasoning,
            error=r.error,
        )
        for r in records
    ]

    return RunDetail(
        id=str(run.id),
        label=run.label or run.model_id,
        model_id=run.model_id,
        model_provider=run.model_provider,
        status=run.status,
        avg_test_pass_rate=run.avg_test_pass_rate,
        avg_correctness=run.avg_correctness,
        avg_code_quality=run.avg_code_quality,
        avg_turns=run.avg_turns,
        problems_run=run.problems_run,
        created_at=run.created_at,
        results=results,
    )


@app.get("/api/compare/{baseline_id}/{candidate_id}", response_model=RegressionReport)
async def compare_runs(baseline_id: str, candidate_id: str, db: AsyncSession = Depends(get_db)):
    baseline_run = await db.get(EvalRun, baseline_id)
    candidate_run = await db.get(EvalRun, candidate_id)

    if not baseline_run or not candidate_run:
        raise HTTPException(status_code=404, detail="One or both runs not found")

    async def get_results(run_id: str) -> list[ProblemResult]:
        res = await db.execute(
            select(ProblemResultRecord).where(ProblemResultRecord.run_id == run_id)
        )
        return [
            ProblemResult(
                problem_id=r.problem_id,
                problem_title=r.problem_title,
                difficulty=r.difficulty,
                final_code=r.final_code,
                test_pass_rate=r.test_pass_rate,
                correctness_score=r.correctness_score,
                code_quality_score=r.code_quality_score,
                turns_taken=r.turns_taken,
                self_corrected=r.self_corrected,
                agent_trace=r.agent_trace or [],
            )
            for r in res.scalars().all()
        ]

    baseline_results = await get_results(baseline_id)
    candidate_results = await get_results(candidate_id)

    regression = compute_regression(baseline_results, candidate_results)

    return RegressionReport(
        baseline_run_id=baseline_id,
        candidate_run_id=candidate_id,
        baseline_label=baseline_run.label or baseline_run.model_id,
        candidate_label=candidate_run.label or candidate_run.model_id,
        overall_regressed=regression["overall_regressed"],
        metric_diffs=[MetricDiff(**d) for d in regression["metric_diffs"]],
        regressed_problems=regression["regressed_problems"],
    )

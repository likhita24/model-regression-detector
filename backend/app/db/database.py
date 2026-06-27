import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, Integer, String, Boolean, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

engine = create_async_engine(settings.async_database_url, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class EvalRun(Base):
    __tablename__ = "eval_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    label = Column(String(200))
    model_id = Column(String(100), nullable=False)
    model_provider = Column(String(50), nullable=False)
    status = Column(String(20), default="running")
    avg_test_pass_rate = Column(Float, nullable=True)
    avg_correctness = Column(Float, nullable=True)
    avg_code_quality = Column(Float, nullable=True)
    avg_turns = Column(Float, nullable=True)
    problems_run = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class ProblemResultRecord(Base):
    __tablename__ = "problem_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    problem_id = Column(String(100), nullable=False)
    problem_title = Column(String(200))
    difficulty = Column(String(20))
    final_code = Column(Text, nullable=True)
    test_pass_rate = Column(Float, default=0.0)
    correctness_score = Column(Float, default=0.0)
    code_quality_score = Column(Float, default=0.0)
    turns_taken = Column(Integer, default=0)
    self_corrected = Column(Boolean, default=False)
    agent_trace = Column(JSON, default=list)
    judge_reasoning = Column(Text, nullable=True)
    error = Column(Text, nullable=True)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

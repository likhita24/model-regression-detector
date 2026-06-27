# Model Regression Detector

An agentic evaluation system that benchmarks LLM coding agents across model versions and automatically detects performance regressions.

## What it does

- Runs a **LangGraph ReAct agent** against a benchmark of 8 coding problems (easy → hard)
- The agent self-corrects across up to 5 turns using a sandboxed `run_code` tool
- A **Claude-as-judge** scores each solution on correctness and code quality (0–10)
- Compare any two runs to detect regressions: flags metrics that drop >10% relative
- Full agent trace visible in the UI — see exactly which turn the model self-corrected

## Architecture

```
┌─────────────────────────────────────────────────┐
│                   Frontend (Next.js)             │
│  Dashboard → Run Detail → Compare → Problems     │
└────────────────────┬────────────────────────────┘
                     │ REST API
┌────────────────────▼────────────────────────────┐
│              Backend (FastAPI)                   │
│                                                  │
│  POST /api/runs  ──►  LangGraph ReAct Agent     │
│                          │                       │
│                     run_code tool                │
│                    (subprocess sandbox)          │
│                          │                       │
│                   LLM-as-Judge                   │
│                  (Claude Sonnet)                 │
│                          │                       │
│                   PostgreSQL                     │
└──────────────────────────────────────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Agent framework | LangGraph ReAct |
| Backend | FastAPI + asyncpg |
| LLM Judge | Claude Sonnet (`claude-sonnet-4-6`) |
| Agent models | Claude Haiku / Sonnet / Ollama |
| Database | PostgreSQL 16 |
| Frontend | Next.js 15, Tailwind v4 |
| Code execution | Python subprocess (sandboxed, 10s timeout) |

## Benchmark Problems

| ID | Title | Difficulty |
|----|-------|-----------|
| fizzbuzz | FizzBuzz | Easy |
| palindrome | Palindrome Check | Easy |
| fibonacci | Fibonacci | Easy |
| two_sum | Two Sum | Medium |
| valid_parentheses | Valid Parentheses | Medium |
| max_subarray | Max Subarray | Medium |
| lcs | Longest Common Subsequence | Hard |
| merge_intervals | Merge Intervals | Hard |

## Regression Detection

A regression is flagged when any metric drops more than **10% relative** between baseline and candidate:

```
regressed = (baseline - candidate) / baseline > 0.10
```

Metrics tracked:
- `test_pass_rate` — fraction of test cases passed
- `correctness_score` — LLM judge score 0–10
- `code_quality_score` — LLM judge score 0–10

## Quick Start

### With Docker

```bash
# Clone and set your API key
cp backend/.env.example backend/.env
# Edit .env: ANTHROPIC_API_KEY=sk-ant-...

docker compose up -d
```

- Frontend: http://localhost:3001
- Backend: http://localhost:8001/api/health

### Local Dev

**Backend:**
```bash
cd backend
pip install -r requirements.txt
# Set up PostgreSQL locally
uvicorn app.main:app --reload --port 8001
```

**Frontend:**
```bash
cd frontend
npm install
echo "NEXT_PUBLIC_API_URL=http://localhost:8001" > .env.local
npm run dev -- --port 3001
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ANTHROPIC_API_KEY` | Anthropic API key (required for Claude models + judge) | — |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://...` |
| `JUDGE_MODEL` | Model used for LLM-as-judge scoring | `claude-sonnet-4-6` |
| `DEFAULT_AGENT_MODEL` | Default model for the coding agent | `claude-haiku-4-5-20251001` |
| `OLLAMA_BASE_URL` | Ollama endpoint (for local model runs) | `http://localhost:11434` |
| `CORS_ORIGINS` | Comma-separated allowed origins | `http://localhost:3000` |

## Talking Points

- **LangGraph ReAct** — multi-turn tool-use loop with deterministic state machine, not just a prompt chain
- **Sandboxed execution** — banned imports (`os`, `subprocess`, `socket`, etc.), 10s timeout, eval-based output comparison
- **LLM-as-judge** — same judge model for all runs ensures consistent scoring across comparisons
- **Regression threshold** — 10% relative drop chosen to avoid noise from run-to-run variance while catching real degradations
- **Async FastAPI** — eval runs as background tasks; polling via `/api/runs/{id}` with 4s frontend refresh

## License

MIT

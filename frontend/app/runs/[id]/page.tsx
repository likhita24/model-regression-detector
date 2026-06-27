"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import { AgentTurn, ProblemResult, RunDetail } from "@/types";

const DIFF_COLOR = { easy: "#22c55e", medium: "#f59e0b", hard: "#ef4444" };

function ScoreBar({ value, max = 10 }: { value: number; max?: number }) {
  const pct = (value / max) * 100;
  const color = pct >= 80 ? "var(--c-ok)" : pct >= 50 ? "var(--c-warn)" : "var(--c-bad)";
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 rounded-full overflow-hidden" style={{ background: "var(--c-surface-2)" }}>
        <div style={{ width: `${pct}%`, background: color, height: "100%", borderRadius: 99, transition: "width 0.4s" }} />
      </div>
      <span className="text-xs font-mono w-8 text-right" style={{ color: "var(--c-text)" }}>{value.toFixed(1)}</span>
    </div>
  );
}

function AgentTrace({ trace }: { trace: AgentTurn[] }) {
  if (!trace.length) return null;
  return (
    <div className="space-y-2 mt-3">
      {trace.map((turn) => (
        <div key={turn.turn} className="rounded-lg p-3 text-xs space-y-1" style={{ background: "var(--c-surface-2)", border: "1px solid var(--c-border)" }}>
          <p className="font-semibold" style={{ color: "var(--c-text-muted)" }}>Turn {turn.turn}</p>
          {turn.passed_tests != null && (
            <p style={{ color: turn.passed_tests === turn.total_tests ? "var(--c-ok)" : "var(--c-warn)" }}>
              {turn.passed_tests}/{turn.total_tests} tests passed
            </p>
          )}
          {turn.code && (
            <pre className="overflow-x-auto text-[11px] leading-relaxed mt-1 p-2 rounded" style={{ background: "var(--c-bg)", color: "var(--c-text-muted)" }}>
              {turn.code.slice(0, 400)}{turn.code.length > 400 ? "\n…" : ""}
            </pre>
          )}
        </div>
      ))}
    </div>
  );
}

function ProblemCard({ result }: { result: ProblemResult }) {
  const [expanded, setExpanded] = useState(false);
  const passColor = result.test_pass_rate >= 0.8 ? "var(--c-ok)" : result.test_pass_rate >= 0.5 ? "var(--c-warn)" : "var(--c-bad)";

  return (
    <div className="card space-y-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-sm font-semibold" style={{ color: "var(--c-text)" }}>{result.problem_title}</span>
            <span className="badge text-[10px]" style={{ color: DIFF_COLOR[result.difficulty as keyof typeof DIFF_COLOR], border: `1px solid ${DIFF_COLOR[result.difficulty as keyof typeof DIFF_COLOR]}30`, background: `${DIFF_COLOR[result.difficulty as keyof typeof DIFF_COLOR]}15` }}>
              {result.difficulty}
            </span>
            {result.self_corrected && <span className="badge badge-ok text-[10px]">self-corrected</span>}
            {result.error && <span className="badge badge-bad text-[10px]">error</span>}
          </div>
          {result.judge_reasoning && (
            <p className="text-xs mt-1" style={{ color: "var(--c-text-muted)" }}>{result.judge_reasoning}</p>
          )}
        </div>
        <div className="text-right shrink-0">
          <span className="text-xl font-black font-mono" style={{ color: passColor }}>
            {Math.round(result.test_pass_rate * 100)}%
          </span>
          <p className="text-[10px]" style={{ color: "var(--c-text-muted)" }}>{result.turns_taken} turns</p>
        </div>
      </div>

      <div className="space-y-1.5">
        <div className="flex items-center gap-3">
          <span className="text-xs w-24 shrink-0" style={{ color: "var(--c-text-muted)" }}>Correctness</span>
          <ScoreBar value={result.correctness_score} />
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs w-24 shrink-0" style={{ color: "var(--c-text-muted)" }}>Code Quality</span>
          <ScoreBar value={result.code_quality_score} />
        </div>
      </div>

      <button onClick={() => setExpanded((v) => !v)} className="text-xs" style={{ color: "var(--c-text-muted)" }}>
        {expanded ? "Hide agent trace ▲" : "Show agent trace ▼"}
      </button>
      {expanded && <AgentTrace trace={result.agent_trace} />}
    </div>
  );
}

export default function RunDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [run, setRun] = useState<RunDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    const fetch = () => api.getRun(id).then(setRun).catch(console.error);
    fetch();
    const interval = setInterval(() => {
      if (run?.status === "running") fetch();
    }, 4000);
    return () => clearInterval(interval);
  }, [id, run?.status]);

  useEffect(() => {
    setLoading(false);
  }, [run]);

  if (loading || !run) return <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>Loading…</p>;

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <Link href="/" className="text-xs mb-1 block" style={{ color: "var(--c-text-muted)" }}>← All Runs</Link>
          <h1 className="text-xl font-bold" style={{ color: "var(--c-text)" }}>{run.label}</h1>
          <p className="text-xs mt-0.5" style={{ color: "var(--c-text-muted)" }}>
            {run.model_id} · {run.model_provider} · {new Date(run.created_at).toLocaleString()}
          </p>
        </div>
        <Link href="/compare" className="btn-outline text-xs">Compare Runs →</Link>
      </div>

      {/* Aggregate scores */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {[
          { label: "Avg Pass Rate", value: run.avg_test_pass_rate != null ? `${Math.round(run.avg_test_pass_rate * 100)}%` : "—" },
          { label: "Avg Correctness", value: run.avg_correctness?.toFixed(1) ?? "—" },
          { label: "Avg Code Quality", value: run.avg_code_quality?.toFixed(1) ?? "—" },
          { label: "Avg Turns", value: run.avg_turns?.toFixed(1) ?? "—" },
        ].map(({ label, value }) => (
          <div key={label} className="card text-center">
            <p className="text-[10px] uppercase tracking-wider mb-1" style={{ color: "var(--c-text-muted)" }}>{label}</p>
            <p className="text-2xl font-black font-mono" style={{ color: "var(--c-primary)" }}>{value}</p>
          </div>
        ))}
      </div>

      {run.status === "running" && (
        <p className="text-sm" style={{ color: "var(--c-warn)" }}>⏳ Run in progress — {run.problems_run} completed so far…</p>
      )}

      <div className="space-y-3">
        <p className="text-xs font-bold uppercase tracking-widest" style={{ color: "var(--c-text-muted)" }}>Problem Results</p>
        {run.results.length === 0 ? (
          <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>Waiting for results…</p>
        ) : (
          run.results.map((r) => <ProblemCard key={r.problem_id} result={r} />)
        )}
      </div>
    </div>
  );
}

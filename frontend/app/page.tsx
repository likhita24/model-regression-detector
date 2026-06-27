"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { Problem, RunSummary } from "@/types";

const MODELS = [
  { id: "claude-haiku-4-5-20251001", provider: "anthropic", label: "Claude Haiku" },
  { id: "claude-sonnet-4-6",         provider: "anthropic", label: "Claude Sonnet" },
  { id: "llama3.1",                  provider: "ollama",    label: "Ollama llama3.1" },
];

function ScoreBadge({ value, of = 1 }: { value?: number | null; of?: number }) {
  if (value == null) return <span style={{ color: "var(--c-text-muted)" }}>—</span>;
  const pct = of === 1 ? value : value / of;
  const cls = pct >= 0.8 ? "badge-ok" : pct >= 0.5 ? "badge-warn" : "badge-bad";
  const display = of === 1 ? `${Math.round(pct * 100)}%` : `${value.toFixed(1)}`;
  return <span className={`badge ${cls}`}>{display}</span>;
}

function StatusDot({ status }: { status: string }) {
  const color = status === "completed" ? "var(--c-ok)" : status === "running" ? "var(--c-warn)" : "var(--c-bad)";
  return <span className="inline-block w-2 h-2 rounded-full mr-1.5" style={{ background: color }} />;
}

export default function DashboardPage() {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [problems, setProblems] = useState<Problem[]>([]);
  const [loading, setLoading] = useState(true);
  const [launching, setLaunching] = useState(false);
  const [selectedModel, setSelectedModel] = useState(MODELS[0]);
  const [selectedProblems, setSelectedProblems] = useState<string[]>([]);
  const [label, setLabel] = useState("");

  const fetchRuns = () =>
    api.listRuns().then(setRuns).catch(console.error).finally(() => setLoading(false));

  useEffect(() => {
    fetchRuns();
    api.getProblems().then(setProblems).catch(console.error);
    const interval = setInterval(fetchRuns, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleLaunch = async () => {
    setLaunching(true);
    try {
      await api.startRun({
        config: { model_id: selectedModel.id, model_provider: selectedModel.provider as "anthropic" | "ollama", label: label || undefined },
        problem_ids: selectedProblems.length > 0 ? selectedProblems : undefined,
      });
      setLabel("");
      setSelectedProblems([]);
      await fetchRuns();
    } catch (e) { console.error(e); }
    finally { setLaunching(false); }
  };

  return (
    <div className="space-y-10">
      <div>
        <h1 className="text-2xl font-bold" style={{ color: "var(--c-text)" }}>Eval Runs</h1>
        <p className="text-sm mt-1" style={{ color: "var(--c-text-muted)" }}>
          Run a coding agent against the benchmark, then compare runs to detect regressions.
        </p>
      </div>

      <div className="card space-y-5">
        <p className="text-sm font-semibold" style={{ color: "var(--c-text)" }}>New Run</p>
        <div className="flex flex-wrap gap-3">
          {MODELS.map((m) => (
            <button key={m.id} onClick={() => setSelectedModel(m)} className="text-xs px-3 py-1.5 rounded-lg transition-all"
              style={{ border: `1px solid ${selectedModel.id === m.id ? "var(--c-primary)" : "var(--c-border)"}`, background: selectedModel.id === m.id ? "rgba(99,102,241,0.12)" : "transparent", color: selectedModel.id === m.id ? "var(--c-primary)" : "var(--c-text-muted)" }}>
              {m.label}
            </button>
          ))}
        </div>
        <input type="text" placeholder="Run label (optional)" value={label} onChange={(e) => setLabel(e.target.value)}
          className="w-full text-sm rounded-lg px-3 py-2 outline-none"
          style={{ background: "var(--c-surface-2)", border: "1px solid var(--c-border)", color: "var(--c-text)" }} />
        <div>
          <p className="text-xs mb-2" style={{ color: "var(--c-text-muted)" }}>Problems — leave blank to run all {problems.length}</p>
          <div className="flex flex-wrap gap-2">
            {problems.map((p) => {
              const sel = selectedProblems.includes(p.id);
              return (
                <button key={p.id} onClick={() => setSelectedProblems((prev) => sel ? prev.filter((id) => id !== p.id) : [...prev, p.id])}
                  className="text-xs px-2.5 py-1 rounded-lg transition-all"
                  style={{ border: `1px solid ${sel ? "var(--c-primary)" : "var(--c-border)"}`, background: sel ? "rgba(99,102,241,0.1)" : "transparent", color: sel ? "var(--c-primary)" : "var(--c-text-muted)" }}>
                  {p.title}
                </button>
              );
            })}
          </div>
        </div>
        <button className="btn" onClick={handleLaunch} disabled={launching}>
          {launching ? "Launching…" : "Launch Eval Run →"}
        </button>
      </div>

      {loading ? (
        <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>Loading…</p>
      ) : runs.length === 0 ? (
        <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>No runs yet. Launch one above.</p>
      ) : (
        <div className="space-y-2">
          {runs.map((run) => (
            <Link key={run.id} href={`/runs/${run.id}`} className="block rounded-xl p-4 transition-colors"
              style={{ background: "var(--c-surface)", border: "1px solid var(--c-border)" }}>
              <div className="flex items-center justify-between gap-4">
                <div className="flex items-center gap-2 min-w-0">
                  <StatusDot status={run.status} />
                  <span className="text-sm font-medium truncate" style={{ color: "var(--c-text)" }}>{run.label}</span>
                </div>
                <div className="flex items-center gap-5 shrink-0">
                  {[
                    { label: "Pass Rate", value: run.avg_test_pass_rate, of: 1 },
                    { label: "Correctness", value: run.avg_correctness, of: 10 },
                    { label: "Quality", value: run.avg_code_quality, of: 10 },
                  ].map(({ label, value, of }) => (
                    <div key={label} className="text-right">
                      <p className="text-[10px] uppercase tracking-wider" style={{ color: "var(--c-text-muted)" }}>{label}</p>
                      <ScoreBadge value={value} of={of} />
                    </div>
                  ))}
                  <div className="text-right">
                    <p className="text-[10px] uppercase tracking-wider" style={{ color: "var(--c-text-muted)" }}>Avg Turns</p>
                    <span className="text-sm font-mono" style={{ color: "var(--c-text)" }}>{run.avg_turns?.toFixed(1) ?? "—"}</span>
                  </div>
                </div>
              </div>
              <p className="text-xs mt-1.5" style={{ color: "var(--c-text-muted)" }}>
                {run.model_id} · {run.problems_run} problems · {new Date(run.created_at).toLocaleString()}
              </p>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { MetricDiff, RegressionReport, RunSummary } from "@/types";

const METRIC_LABELS: Record<string, string> = {
  test_pass_rate: "Test Pass Rate",
  correctness_score: "Correctness (LLM Judge)",
  code_quality_score: "Code Quality (LLM Judge)",
};

function DiffRow({ diff }: { diff: MetricDiff }) {
  const isPassRate = diff.metric === "test_pass_rate";
  const fmt = (v: number) => isPassRate ? `${Math.round(v * 100)}%` : v.toFixed(2);
  const deltaFmt = isPassRate
    ? `${diff.delta >= 0 ? "+" : ""}${Math.round(diff.delta * 100)}%`
    : `${diff.delta >= 0 ? "+" : ""}${diff.delta.toFixed(2)}`;

  return (
    <div className="flex items-center justify-between py-3" style={{ borderBottom: "1px solid var(--c-border)" }}>
      <div className="flex items-center gap-3">
        {diff.regressed && <span className="text-base">⚠️</span>}
        <span className="text-sm" style={{ color: "var(--c-text)" }}>{METRIC_LABELS[diff.metric] ?? diff.metric}</span>
      </div>
      <div className="flex items-center gap-6 text-sm font-mono">
        <span style={{ color: "var(--c-text-muted)" }}>{fmt(diff.baseline)}</span>
        <span style={{ color: "var(--c-text-muted)" }}>→</span>
        <span style={{ color: "var(--c-text)" }}>{fmt(diff.candidate)}</span>
        <span className="font-bold w-16 text-right" style={{ color: diff.delta >= 0 ? "var(--c-ok)" : "var(--c-bad)" }}>
          {deltaFmt}
        </span>
      </div>
    </div>
  );
}

export default function ComparePage() {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [baselineId, setBaselineId] = useState("");
  const [candidateId, setCandidateId] = useState("");
  const [report, setReport] = useState<RegressionReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listRuns().then((r) => setRuns(r.filter((run) => run.status === "completed"))).catch(console.error);
  }, []);

  const handleCompare = async () => {
    if (!baselineId || !candidateId) return;
    setLoading(true);
    setError(null);
    setReport(null);
    try {
      const r = await api.compareRuns(baselineId, candidateId);
      setReport(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Compare failed");
    } finally {
      setLoading(false);
    }
  };

  const completedRuns = runs.filter((r) => r.status === "completed");

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold" style={{ color: "var(--c-text)" }}>Compare Runs</h1>
        <p className="text-sm mt-1" style={{ color: "var(--c-text-muted)" }}>
          Select a baseline and a candidate run to detect regressions across metrics.
        </p>
      </div>

      <div className="card space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[
            { label: "Baseline", value: baselineId, set: setBaselineId },
            { label: "Candidate", value: candidateId, set: setCandidateId },
          ].map(({ label, value, set }) => (
            <div key={label} className="space-y-1.5">
              <p className="text-xs font-semibold" style={{ color: "var(--c-text-muted)" }}>{label}</p>
              <select
                value={value}
                onChange={(e) => set(e.target.value)}
                className="w-full text-sm rounded-lg px-3 py-2 outline-none"
                style={{ background: "var(--c-surface-2)", border: "1px solid var(--c-border)", color: "var(--c-text)" }}
              >
                <option value="">Select a run…</option>
                {completedRuns.map((r) => (
                  <option key={r.id} value={r.id}>{r.label} ({r.model_id})</option>
                ))}
              </select>
            </div>
          ))}
        </div>

        <button className="btn" onClick={handleCompare} disabled={!baselineId || !candidateId || loading}>
          {loading ? "Comparing…" : "Run Regression Check →"}
        </button>
      </div>

      {error && (
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: "var(--c-bad-bg)", border: "1px solid var(--c-bad-border)", color: "var(--c-bad)" }}>
          {error}
        </div>
      )}

      {report && (
        <div className="space-y-6">
          {/* Verdict */}
          <div
            className="card flex items-center gap-4"
            style={{
              background: report.overall_regressed ? "var(--c-bad-bg)" : "var(--c-ok-bg)",
              borderColor: report.overall_regressed ? "var(--c-bad-border)" : "var(--c-ok-border)",
            }}
          >
            <span className="text-3xl">{report.overall_regressed ? "⚠️" : "✅"}</span>
            <div>
              <p className="text-base font-bold" style={{ color: report.overall_regressed ? "var(--c-bad)" : "var(--c-ok)" }}>
                {report.overall_regressed ? "Regression Detected" : "No Regression"}
              </p>
              <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>
                {report.baseline_label} → {report.candidate_label}
              </p>
            </div>
          </div>

          {/* Metric diffs */}
          <div className="card">
            <p className="text-xs font-bold uppercase tracking-widest mb-3" style={{ color: "var(--c-text-muted)" }}>Metric Comparison</p>
            {report.metric_diffs.map((d) => <DiffRow key={d.metric} diff={d} />)}
          </div>

          {/* Regressed problems */}
          {report.regressed_problems.length > 0 && (
            <div className="card">
              <p className="text-xs font-bold uppercase tracking-widest mb-3" style={{ color: "var(--c-text-muted)" }}>Regressed Problems</p>
              <div className="flex flex-wrap gap-2">
                {report.regressed_problems.map((pid) => (
                  <span key={pid} className="badge badge-bad">{pid}</span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

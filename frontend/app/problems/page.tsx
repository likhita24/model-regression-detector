"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Problem } from "@/types";

const DIFF_COLOR = { easy: "#22c55e", medium: "#f59e0b", hard: "#ef4444" };

export default function ProblemsPage() {
  const [problems, setProblems] = useState<Problem[]>([]);
  const [expanded, setExpanded] = useState<string | null>(null);

  useEffect(() => {
    api.getProblems().then(setProblems).catch(console.error);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold" style={{ color: "var(--c-text)" }}>Benchmark Problems</h1>
        <p className="text-sm mt-1" style={{ color: "var(--c-text-muted)" }}>{problems.length} problems across easy, medium, and hard difficulty.</p>
      </div>

      <div className="space-y-2">
        {problems.map((p) => (
          <div key={p.id} className="card cursor-pointer" onClick={() => setExpanded(expanded === p.id ? null : p.id)}>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <span className="text-sm font-semibold" style={{ color: "var(--c-text)" }}>{p.title}</span>
                <span className="badge text-[10px]" style={{ color: DIFF_COLOR[p.difficulty], border: `1px solid ${DIFF_COLOR[p.difficulty]}30`, background: `${DIFF_COLOR[p.difficulty]}15` }}>
                  {p.difficulty}
                </span>
              </div>
              <span className="text-xs" style={{ color: "var(--c-text-muted)" }}>{p.test_cases.length} tests ▾</span>
            </div>

            {expanded === p.id && (
              <div className="mt-4 space-y-3">
                <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>{p.description}</p>
                <pre className="text-xs rounded-lg p-3 overflow-x-auto" style={{ background: "var(--c-surface-2)", color: "var(--c-primary)" }}>
                  {p.function_signature}
                </pre>
                <div className="space-y-1.5">
                  <p className="text-xs font-semibold" style={{ color: "var(--c-text-muted)" }}>Test Cases</p>
                  {p.test_cases.map((tc, i) => (
                    <div key={i} className="flex gap-3 text-xs font-mono" style={{ color: "var(--c-text-muted)" }}>
                      <span style={{ color: "var(--c-text)" }}>{tc.input}</span>
                      <span>→</span>
                      <span style={{ color: "var(--c-ok)" }}>{tc.expected_output}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

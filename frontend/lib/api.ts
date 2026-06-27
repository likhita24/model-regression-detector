import { Problem, RegressionReport, RunDetail, RunSummary } from "@/types";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, init);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  getProblems: () => req<Problem[]>("/api/datasets/problems"),
  startRun: (body: {
    config: { model_id: string; model_provider: string; label?: string };
    problem_ids?: string[];
  }) => req<RunSummary>("/api/runs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  listRuns: () => req<RunSummary[]>("/api/runs"),
  getRun: (id: string) => req<RunDetail>(`/api/runs/${id}`),
  compareRuns: (baselineId: string, candidateId: string) =>
    req<RegressionReport>(`/api/compare/${baselineId}/${candidateId}`),
};

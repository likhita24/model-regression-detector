export interface AgentTurn {
  turn: number;
  code?: string;
  stdout?: string;
  stderr?: string;
  passed_tests?: number;
  total_tests?: number;
}

export interface ProblemResult {
  problem_id: string;
  problem_title: string;
  difficulty: "easy" | "medium" | "hard";
  final_code?: string;
  test_pass_rate: number;
  correctness_score: number;
  code_quality_score: number;
  turns_taken: number;
  self_corrected: boolean;
  agent_trace: AgentTurn[];
  judge_reasoning?: string;
  error?: string;
}

export interface RunSummary {
  id: string;
  label: string;
  model_id: string;
  model_provider: string;
  status: "running" | "completed" | "failed";
  avg_test_pass_rate?: number;
  avg_correctness?: number;
  avg_code_quality?: number;
  avg_turns?: number;
  problems_run: number;
  created_at: string;
}

export interface RunDetail extends RunSummary {
  results: ProblemResult[];
}

export interface MetricDiff {
  metric: string;
  baseline: number;
  candidate: number;
  delta: number;
  regressed: boolean;
}

export interface RegressionReport {
  baseline_run_id: string;
  candidate_run_id: string;
  baseline_label: string;
  candidate_label: string;
  overall_regressed: boolean;
  metric_diffs: MetricDiff[];
  regressed_problems: string[];
}

export interface Problem {
  id: string;
  title: string;
  description: string;
  difficulty: "easy" | "medium" | "hard";
  function_signature: string;
  test_cases: { input: string; expected_output: string }[];
}

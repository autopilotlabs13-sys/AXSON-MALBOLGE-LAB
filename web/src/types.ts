export interface ProgramSummary {
  id: string;
  title: string;
  cases: string[];
}

export interface ProgramDetail {
  id: string;
  title: string;
  file: string;
  description: string;
  provenance: string;
  cases: string[];
  source: string;
}

export interface RunOutcome {
  status: string;
  output_text: string;
  steps: number | null;
  wall_time_s: number;
  cpu_time_s: number | null;
  exit_code: number | null;
  error: string | null;
}

export interface ValidationReport {
  program_id: string;
  case_name: string;
  passed: boolean;
  status: string;
  expected_status: string;
  match_mode: string;
  expected_output: string;
  actual_output: string;
  mismatch: string | null;
  steps: number | null;
  wall_time_s: number;
  cpu_time_s: number | null;
  error: string | null;
}

export interface ValidationResponse {
  program_id: string;
  passed: boolean;
  reports: ValidationReport[];
}

export interface BenchmarkSummary {
  id: string;
  created_at: string;
  program_id: string;
  case_name: string;
  all_passed: boolean;
  wall_median_s: number | null;
}

export interface BenchmarkSample {
  index: number;
  status: string;
  passed: boolean;
  wall_time_s: number;
  cpu_time_s: number | null;
  steps: number | null;
}

export interface BenchmarkRecord {
  id: string;
  created_at: string;
  config: { program_id: string; case_name: string; repeats: number; warmup: number; timeout_s: number; max_steps: number };
  environment: Record<string, string | number | null>;
  samples: BenchmarkSample[];
  summary: {
    samples: number;
    all_passed: boolean;
    wall_min_s: number | null;
    wall_median_s: number | null;
    wall_mean_s: number | null;
    wall_stdev_s: number | null;
    cpu_median_s: number | null;
    steps: number | null;
  };
  notes: string[];
}

export interface Experiment {
  id: number;
  created_at: string;
  title: string;
  program_id: string;
  hypothesis: string;
  observations: string;
  benchmark_id: string | null;
}

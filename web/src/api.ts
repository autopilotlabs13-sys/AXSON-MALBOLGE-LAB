import type {
  BenchmarkRecord,
  BenchmarkSummary,
  Experiment,
  ProgramDetail,
  ProgramSummary,
  RunOutcome,
  ValidationResponse,
} from "./types";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      /* keep statusText */
    }
    throw new Error(`${response.status}: ${detail}`);
  }
  return (await response.json()) as T;
}

const post = <T>(path: string, body: unknown): Promise<T> =>
  request<T>(path, { method: "POST", body: JSON.stringify(body) });

export const api = {
  health: () => request<{ status: string; version: string }>("/api/health"),
  programs: () => request<ProgramSummary[]>("/api/programs"),
  program: (id: string) => request<ProgramDetail>(`/api/programs/${encodeURIComponent(id)}`),
  run: (body: { source?: string; program_id?: string; stdin_text: string; timeout_s: number; max_steps: number }) =>
    post<RunOutcome>("/api/run", body),
  validate: (id: string) =>
    post<ValidationResponse>(`/api/programs/${encodeURIComponent(id)}/validate?timeout_s=10`, {}),
  benchmarks: () => request<BenchmarkSummary[]>("/api/benchmarks"),
  benchmark: (id: string) => request<BenchmarkRecord>(`/api/benchmarks/${encodeURIComponent(id)}`),
  createBenchmark: (body: { program_id: string; case_name: string; repeats: number; warmup: number; timeout_s: number }) =>
    post<BenchmarkRecord>("/api/benchmarks", body),
  experiments: () => request<Experiment[]>("/api/experiments"),
  createExperiment: (body: { title: string; program_id: string; hypothesis: string; observations: string; benchmark_id: string | null }) =>
    post<{ id: number }>("/api/experiments", body),
};

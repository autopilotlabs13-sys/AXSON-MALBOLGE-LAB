import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, within, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "./App";

const PROGRAMS = [
  { id: "cat", title: "Cat (copy input to output)", cases: ["abc"] },
  { id: "hello_cooke", title: "Hello, world (Andrew Cooke)", cases: ["no_input"] },
];
const CAT_DETAIL = {
  id: "cat", title: "Cat (copy input to output)", file: "cat.mb", description: "Echoes input.",
  provenance: "From the specification.", cases: ["abc"], source: "(=BA#9\"=<;:3y7x54-21q/p-,+*)",
};
const HELLO_DETAIL = {
  ...CAT_DETAIL, id: "hello_cooke", title: "Hello, world (Andrew Cooke)", file: "hello_cooke.mb",
  description: "Prints a greeting.", provenance: "Gist.", cases: ["no_input"], source: "(=<`#9]~6ZY",
};

type Route = (method: string, path: string, body: unknown) => { status?: number; json: unknown } | Promise<{ status?: number; json: unknown }>;

function mockApi(routes: Partial<Record<string, Route>> = {}, base?: Route) {
  const calls: { method: string; path: string; body: unknown }[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const path = String(input);
    const method = init?.method ?? "GET";
    const body = init?.body ? JSON.parse(String(init.body)) : undefined;
    calls.push({ method, path, body });
    // longest matching prefix wins, so /api/programs/cat/validate beats /api/programs/cat
    const key = Object.keys(routes).filter((k) => path.startsWith(k)).sort((a, b) => b.length - a.length)[0];
    const handler = (key && routes[key]) || base;
    if (!handler) throw new Error(`unmocked ${method} ${path}`);
    const r = await handler(method, path, body);
    return new Response(JSON.stringify(r.json), {
      status: r.status ?? 200,
      headers: { "content-type": "application/json" },
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  return { fetchMock, calls };
}

function defaultRoutes(extra: Partial<Record<string, Route>> = {}): Partial<Record<string, Route>> {
  return {
    "/api/health": () => ({ json: { status: "ok", version: "0.1.0" } }),
    "/api/programs/cat": () => ({ json: CAT_DETAIL }),
    "/api/programs/hello_cooke": () => ({ json: HELLO_DETAIL }),
    "/api/programs": () => ({ json: PROGRAMS }),
    "/api/benchmarks": () => ({ json: [] }),
    "/api/experiments": () => ({ json: [] }),
    ...extra,
  };
}

async function openSection(name: string) {
  fireEvent.click(screen.getByRole("button", { name }));
}

beforeEach(() => {
  vi.unstubAllGlobals();
});

describe("program library", () => {
  it("lists programs and shows the selected program's read-only source and provenance", async () => {
    mockApi(defaultRoutes());
    render(<App />);
    await openSection("Program library");
    const list = await screen.findByRole("list");
    expect(within(list).getByRole("button", { name: "Cat (copy input to output)" })).toBeInTheDocument();
    expect(within(list).getByRole("button", { name: "Hello, world (Andrew Cooke)" })).toBeInTheDocument();
    expect(await screen.findByText("From the specification.")).toBeInTheDocument();
    expect(screen.getByText(/Source \(read-only, as stored\)/)).toBeInTheDocument();
    expect(screen.getByText(/\(=BA#9/)).toBeInTheDocument();
  });

  it("switches the displayed program when another one is selected", async () => {
    mockApi(defaultRoutes());
    render(<App />);
    await openSection("Program library");
    await screen.findByText("From the specification.");
    await userEvent.click(screen.getByRole("button", { name: "Hello, world (Andrew Cooke)" }));
    expect(await screen.findByText("Gist.")).toBeInTheDocument();
  });
});

describe("execution console", () => {
  it("runs the selected library program with the typed standard input", async () => {
    const { calls } = mockApi(defaultRoutes({
      "/api/run": () => ({ json: { status: "halted", output_text: "Hello, world.", steps: 48, wall_time_s: 0.07, cpu_time_s: 0.06, exit_code: 0, error: null } }),
    }));
    render(<App />);
    await openSection("Execution console");
    await userEvent.type(screen.getByLabelText("Standard input"), "abc");
    await userEvent.click(screen.getByRole("button", { name: "Run in isolation" }));
    expect(await screen.findByText("Hello, world.")).toBeInTheDocument();
    const run = calls.find((c) => c.path === "/api/run");
    expect(run?.body).toMatchObject({ program_id: "cat", stdin_text: "abc", timeout_s: 5 });
    expect(screen.getByText("halted")).toBeInTheDocument();
    expect(screen.getByText("Steps: 48")).toBeInTheDocument();
  });

  it("lets the user edit custom source and sends that source, not the library program", async () => {
    const { calls } = mockApi(defaultRoutes({
      "/api/run": () => ({ json: { status: "syntax_error", output_text: "", steps: null, wall_time_s: 0.001, cpu_time_s: null, exit_code: 0, error: "bad" } }),
    }));
    render(<App />);
    await openSection("Execution console");
    await userEvent.selectOptions(screen.getByRole("combobox"), "custom");
    const editor = screen.getByLabelText("Malbolge source") as HTMLTextAreaElement;
    expect(editor).not.toHaveAttribute("readonly");
    fireEvent.change(editor, { target: { value: "x=" } });
    await userEvent.click(screen.getByRole("button", { name: "Run in isolation" }));
    await screen.findByText("syntax_error");
    const run = calls.find((c) => c.path === "/api/run");
    expect(run?.body).toMatchObject({ source: "x=" });
    expect(run?.body).not.toHaveProperty("program_id");
    expect(screen.getByText("bad")).toBeInTheDocument();
  });

  it("shows a loading state while the run is in flight", async () => {
    let finish: () => void = () => {};
    mockApi(defaultRoutes({
      "/api/run": () => new Promise((resolve) => {
        finish = () => resolve({ json: { status: "halted", output_text: "", steps: 1, wall_time_s: 0, cpu_time_s: 0, exit_code: 0, error: null } });
      }),
    }));
    render(<App />);
    await openSection("Execution console");
    await userEvent.click(screen.getByRole("button", { name: "Run in isolation" }));
    const busy = await screen.findByRole("button", { name: "Running…" });
    expect(busy).toBeDisabled();
    finish();
    await waitFor(() => expect(screen.getByRole("button", { name: "Run in isolation" })).toBeEnabled());
  });

  it("renders a timeout outcome with its error, not as success", async () => {
    mockApi(defaultRoutes({
      "/api/run": () => ({ json: { status: "timeout", output_text: "", steps: null, wall_time_s: 5.01, cpu_time_s: null, exit_code: -9, error: "exceeded 5.0s" } }),
    }));
    render(<App />);
    await openSection("Execution console");
    await userEvent.click(screen.getByRole("button", { name: "Run in isolation" }));
    const badge = await screen.findByText("timeout");
    expect(badge).toHaveClass("warn");
    expect(screen.getByText("exceeded 5.0s")).toBeInTheDocument();
    expect(screen.getByText("Steps: unavailable")).toBeInTheDocument();
  });

  it("shows an API error message when the run request fails", async () => {
    mockApi(defaultRoutes({
      "/api/run": () => ({ status: 503, json: { detail: "too many concurrent runs; try again" } }),
    }));
    render(<App />);
    await openSection("Execution console");
    await userEvent.click(screen.getByRole("button", { name: "Run in isolation" }));
    expect(await screen.findByText("503: too many concurrent runs; try again")).toBeInTheDocument();
  });
});

describe("validation results", () => {
  it("runs validation and shows a pass table with per-case details", async () => {
    mockApi(defaultRoutes({
      "/api/programs/cat/validate": () => ({ json: { program_id: "cat", passed: true, reports: [
        { program_id: "cat", case_name: "abc", passed: true, status: "step_limit", expected_status: "step_limit",
          match_mode: "prefix", expected_output: "abc", actual_output: "abc", mismatch: null, steps: 20000,
          wall_time_s: 0.08, cpu_time_s: 0.06, error: null } ] } }),
    }));
    render(<App />);
    await openSection("Validation");
    const validateButtons = await screen.findAllByRole("button", { name: "Validate" });
    await userEvent.click(validateButtons[0]);
    expect(await screen.findByText("all cases passed")).toBeInTheDocument();
    const row = screen.getByRole("cell", { name: "abc" }).closest("tr")!;
    expect(within(row).getByText("pass")).toBeInTheDocument();
    expect(within(row).getByText("20000")).toBeInTheDocument();
  });

  it("reports a mismatch and its explanation", async () => {
    mockApi(defaultRoutes({
      "/api/programs/hello_cooke/validate": () => ({ json: { program_id: "hello_cooke", passed: false, reports: [
        { program_id: "hello_cooke", case_name: "no_input", passed: false, status: "halted", expected_status: "halted",
          match_mode: "exact", expected_output: "X", actual_output: "Hello, world.", mismatch: "expected 'X', got 'Hello, world.'",
          steps: 48, wall_time_s: 0.07, cpu_time_s: null, error: null } ] } }),
    }));
    render(<App />);
    await openSection("Validation");
    const buttons = await screen.findAllByRole("button", { name: "Validate" });
    await userEvent.click(buttons[1]);
    expect(await screen.findByText("mismatch found")).toBeInTheDocument();
    expect(screen.getByText("expected 'X', got 'Hello, world.'")).toBeInTheDocument();
  });
});

describe("benchmark history", () => {
  const SUMMARY = { id: "abcdef12-0000", created_at: "2026-12-31T11:00:00+00:00", program_id: "cat", case_name: "abc", all_passed: true, wall_median_s: 0.0749 };
  const RECORD = {
    id: "abcdef12-0000", created_at: "2026-12-31T11:00:00+00:00",
    config: { program_id: "cat", case_name: "abc", repeats: 2, warmup: 0, timeout_s: 10, max_steps: 20000 },
    environment: { python_version: "3.15.2", platform: "macOS" },
    samples: [
      { index: 0, status: "step_limit", passed: true, wall_time_s: 0.075, cpu_time_s: 0.066, steps: 20000 },
      { index: 1, status: "step_limit", passed: true, wall_time_s: 0.074, cpu_time_s: null, steps: 20000 },
    ],
    summary: { samples: 2, all_passed: true, wall_min_s: 0.074, wall_median_s: 0.0745, wall_mean_s: 0.0745, wall_stdev_s: 0.0007, cpu_median_s: 0.066, steps: 20000 },
    notes: ["CPU time unavailable on this platform for some samples"],
  };

  it("lists earlier benchmarks and opens one to show samples, environment and exports", async () => {
    mockApi(defaultRoutes({
      "/api/benchmarks/abcdef12-0000": () => ({ json: RECORD }),
      "/api/benchmarks": () => ({ json: [SUMMARY] }),
    }));
    render(<App />);
    await openSection("Benchmarks");
    const row = (await screen.findByText("cat / abc")).closest("tr")!;
    await userEvent.click(row);
    expect(await screen.findByText("Benchmark abcdef12")).toBeInTheDocument();
    expect(screen.getByText("Note: CPU time unavailable on this platform for some samples")).toBeInTheDocument();
    expect(screen.getByText("Export CSV").closest("a")).toHaveAttribute("href", "/api/benchmarks/abcdef12-0000/export?fmt=csv");
    expect(screen.getByText(/"python_version": "3.15.2"/)).toBeInTheDocument();
    expect(screen.getByText("unavailable", { selector: "td" })).toBeInTheDocument(); // CPU time not measured
  });

  it("runs a new benchmark with the chosen repeats and refreshes the history", async () => {
    let posted: unknown = null;
    mockApi(defaultRoutes({
      "/api/benchmarks": (method, _p, body) => {
        if (method === "POST") { posted = body; return { status: 201, json: RECORD }; }
        return { json: [SUMMARY] };
      },
    }));
    render(<App />);
    await openSection("Benchmarks");
    const repeats = await screen.findByRole("spinbutton", { name: "Repeats" });
    fireEvent.change(repeats, { target: { value: "2" } });
    await userEvent.click(screen.getByRole("button", { name: "Run benchmark" }));
    await waitFor(() => expect(posted).toMatchObject({ program_id: "cat", case_name: "abc", repeats: 2 }));
    expect(await screen.findByText("Benchmark abcdef12")).toBeInTheDocument();
  });

  it("shows an error state when the history cannot be loaded", async () => {
    mockApi(defaultRoutes({
      "/api/benchmarks": () => ({ status: 500, json: { detail: "database is locked" } }),
    }));
    render(<App />);
    await openSection("Benchmarks");
    expect(await screen.findByText("500: database is locked")).toBeInTheDocument();
  });
});

describe("experiments", () => {
  it("saves a research record and shows it in the list", async () => {
    let saved: unknown = null;
    mockApi(defaultRoutes({
      "/api/experiments": (method, _p, body) => {
        if (method === "POST") { saved = body; return { status: 201, json: { id: 7 } }; }
        return { json: [] };
      },
    }));
    render(<App />);
    await openSection("Experiments");
    await userEvent.type(await screen.findByRole("textbox", { name: /Title/ }), "Cat timing");
    await userEvent.click(screen.getByRole("button", { name: "Save record" }));
    await waitFor(() => expect(saved).toMatchObject({ title: "Cat timing", benchmark_id: null }));
  });
});

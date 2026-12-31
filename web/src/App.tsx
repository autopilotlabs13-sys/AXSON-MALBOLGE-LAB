import { useEffect, useState, type FormEvent } from "react";
import { api } from "./api";
import type {
  BenchmarkRecord,
  BenchmarkSummary,
  Experiment,
  ProgramDetail,
  ProgramSummary,
  RunOutcome,
  ValidationResponse,
} from "./types";

type Section = "overview" | "library" | "console" | "validation" | "benchmarks" | "experiments";

const SECTIONS: { id: Section; label: string }[] = [
  { id: "overview", label: "Overview" },
  { id: "library", label: "Program library" },
  { id: "console", label: "Execution console" },
  { id: "validation", label: "Validation" },
  { id: "benchmarks", label: "Benchmarks" },
  { id: "experiments", label: "Experiments" },
];

function fmt(value: number | null | undefined, digits = 4): string {
  return value === null || value === undefined ? "unavailable" : value.toFixed(digits);
}

function ErrorBox({ error }: { error: string | null }) {
  return error ? <div className="alert">{error}</div> : null;
}

export default function App() {
  const [section, setSection] = useState<Section>("overview");
  const [programs, setPrograms] = useState<ProgramSummary[]>([]);
  const [health, setHealth] = useState<string>("checking…");
  const [loadError, setLoadError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);

  useEffect(() => {
    api.health().then((h) => setHealth(`online · v${h.version}`)).catch(() => setHealth("offline"));
    api.programs().then((p) => {
      setPrograms(p);
      if (p.length) setSelected(p[0].id);
    }).catch((e: Error) => setLoadError(e.message));
  }, []);

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <img className="brand-logo" src="/logo.webp" alt="AXSON MALBOLGE LAB logo" width="64" height="64" />
          <strong>AXSON MALBOLGE LAB</strong>
          <span>Engineering intelligence through an unconventional language</span>
        </div>
        <nav>
          {SECTIONS.map((s) => (
            <button key={s.id} className={section === s.id ? "active" : ""} onClick={() => setSection(s.id)}>
              {s.label}
            </button>
          ))}
        </nav>
        <div className="status">Service: {health}</div>
      </aside>
      <main>
        <ErrorBox error={loadError} />
        {section === "overview" && <Overview programs={programs} />}
        {section === "library" && (
          <Library programs={programs} selected={selected} onSelect={setSelected} />
        )}
        {section === "console" && <Console programs={programs} selected={selected} />}
        {section === "validation" && <Validation programs={programs} />}
        {section === "benchmarks" && <Benchmarks programs={programs} selected={selected} />}
        {section === "experiments" && <Experiments programs={programs} />}
      </main>
    </div>
  );
}

function Overview({ programs }: { programs: ProgramSummary[] }) {
  return (
    <section>
      <h1>Overview</h1>
      <p className="lede">
        A research environment for Malbolge programs. Execution runs in isolated child processes with
        timeouts and limits. Benchmarks record only measured values.
      </p>
      <div className="cards">
        <div className="card"><span>Programs</span><strong>{programs.length}</strong></div>
        <div className="card"><span>Test cases</span><strong>{programs.reduce((n, p) => n + p.cases.length, 0)}</strong></div>
      </div>
      <h2>Status of this build</h2>
      <ul>
        <li>Implemented: interpreter, isolated runtime, library, I/O lab, validator, benchmarks with JSON/CSV export, experiment records.</li>
        <li>Not implemented: user-uploaded program storage, hard memory limits (a watchdog is used instead), authentication or multi-user access control.</li>
      </ul>
    </section>
  );
}

function Library({
  programs,
  selected,
  onSelect,
}: {
  programs: ProgramSummary[];
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  const [detail, setDetail] = useState<ProgramDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!selected) return;
    setError(null);
    api.program(selected).then(setDetail).catch((e: Error) => setError(e.message));
  }, [selected]);

  return (
    <section>
      <h1>Program library</h1>
      <div className="split">
        <ul className="list">
          {programs.map((p) => (
            <li key={p.id}>
              <button className={selected === p.id ? "active" : ""} onClick={() => onSelect(p.id)}>
                {p.title}
              </button>
            </li>
          ))}
        </ul>
        <div className="panel">
          <ErrorBox error={error} />
          {detail && (
            <>
              <h2>{detail.title}</h2>
              <p>{detail.description}</p>
              <p className="muted"><strong>Provenance:</strong> {detail.provenance}</p>
              <p className="muted"><strong>File:</strong> {detail.file} · <strong>Cases:</strong> {detail.cases.join(", ")}</p>
              <h3>Source (read-only, as stored)</h3>
              <pre className="code">{detail.source}</pre>
            </>
          )}
        </div>
      </div>
    </section>
  );
}

function Console({ programs, selected }: { programs: ProgramSummary[]; selected: string | null }) {
  const [mode, setMode] = useState<"library" | "custom">("library");
  const [source, setSource] = useState("");
  const [stdin, setStdin] = useState("");
  const [timeout, setTimeoutS] = useState(5);
  const [outcome, setOutcome] = useState<RunOutcome | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (mode === "library" && selected) {
      api.program(selected).then((d) => setSource(d.source)).catch((e: Error) => setError(e.message));
    }
  }, [mode, selected]);

  async function run(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const body =
        mode === "library" && selected
          ? { program_id: selected, stdin_text: stdin, timeout_s: timeout, max_steps: 5_000_000 }
          : { source, stdin_text: stdin, timeout_s: timeout, max_steps: 5_000_000 };
      setOutcome(await api.run(body));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <h1>Execution console</h1>
      <form className="panel" onSubmit={run}>
        <div className="row">
          <label>
            Source
            <select value={mode} onChange={(e) => setMode(e.target.value as "library" | "custom")}>
              <option value="library">Library program</option>
              <option value="custom">Custom source</option>
            </select>
          </label>
          <label>
            Timeout (s)
            <input type="number" min={0.5} max={30} step={0.5} value={timeout} onChange={(e) => setTimeoutS(Number(e.target.value))} />
          </label>
          <span className="muted">{programs.length ? `${programs.length} library programs` : ""}</span>
        </div>
        <textarea className="code" rows={8} value={source} readOnly={mode === "library"} onChange={(e) => setSource(e.target.value)} aria-label="Malbolge source" />
        <label>
          Standard input
          <textarea rows={3} value={stdin} onChange={(e) => setStdin(e.target.value)} />
        </label>
        <button type="submit" disabled={busy}>{busy ? "Running…" : "Run in isolation"}</button>
      </form>
      <ErrorBox error={error} />
      {outcome && <Outcome outcome={outcome} />}
    </section>
  );
}

function Outcome({ outcome }: { outcome: RunOutcome }) {
  return (
    <div className="panel">
      <div className="row">
        <span className={`badge ${outcome.status === "halted" ? "ok" : "warn"}`}>{outcome.status}</span>
        <span>Steps: {outcome.steps ?? "unavailable"}</span>
        <span>Wall: {fmt(outcome.wall_time_s)} s</span>
        <span>CPU: {fmt(outcome.cpu_time_s)} s</span>
        <span>Exit code: {outcome.exit_code ?? "unavailable"}</span>
      </div>
      <ErrorBox error={outcome.error} />
      <h3>Output</h3>
      <pre className="code">{outcome.output_text || "(no output)"}</pre>
    </div>
  );
}

function Validation({ programs }: { programs: ProgramSummary[] }) {
  const [results, setResults] = useState<Record<string, ValidationResponse>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function validate(id: string) {
    setBusy(id);
    setError(null);
    try {
      const r = await api.validate(id);
      setResults((prev) => ({ ...prev, [id]: r }));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
    }
  }

  return (
    <section>
      <h1>Validation results</h1>
      <p className="muted">Runs each declared test case in isolation and compares output with the expected value.</p>
      <ErrorBox error={error} />
      {programs.map((p) => (
        <div className="panel" key={p.id}>
          <div className="row">
            <h2>{p.title}</h2>
            <button onClick={() => validate(p.id)} disabled={busy !== null}>
              {busy === p.id ? "Validating…" : "Validate"}
            </button>
          </div>
          {results[p.id] && (
            <>
              <span className={`badge ${results[p.id].passed ? "ok" : "warn"}`}>
                {results[p.id].passed ? "all cases passed" : "mismatch found"}
              </span>
              <table>
                <thead>
                  <tr><th>Case</th><th>Result</th><th>Status</th><th>Steps</th><th>Wall (s)</th><th>Detail</th></tr>
                </thead>
                <tbody>
                  {results[p.id].reports.map((r) => (
                    <tr key={r.case_name}>
                      <td>{r.case_name}</td>
                      <td>{r.passed ? "pass" : "fail"}</td>
                      <td>{r.status}</td>
                      <td>{r.steps ?? "unavailable"}</td>
                      <td>{fmt(r.wall_time_s)}</td>
                      <td>{r.mismatch ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </div>
      ))}
    </section>
  );
}

function Benchmarks({ programs, selected }: { programs: ProgramSummary[]; selected: string | null }) {
  const [history, setHistory] = useState<BenchmarkSummary[]>([]);
  const [record, setRecord] = useState<BenchmarkRecord | null>(null);
  const [repeats, setRepeats] = useState(5);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const program = programs.find((p) => p.id === selected);
  const [caseName, setCaseName] = useState<string>("");

  const loadHistory = () => api.benchmarks().then(setHistory).catch((e: Error) => setError(e.message));
  useEffect(() => { loadHistory(); }, []);
  useEffect(() => { setCaseName(program?.cases[0] ?? ""); }, [program]);

  async function bench() {
    if (!selected || !caseName) return;
    setBusy(true);
    setError(null);
    try {
      const rec = await api.createBenchmark({ program_id: selected, case_name: caseName, repeats, warmup: 1, timeout_s: 10 });
      setRecord(rec);
      loadHistory();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function open(id: string) {
    setError(null);
    try { setRecord(await api.benchmark(id)); } catch (e) { setError((e as Error).message); }
  }

  return (
    <section>
      <h1>Benchmark history</h1>
      <div className="panel row">
        <span>Program: <strong>{program?.title ?? "none"}</strong></span>
        <label>Case
          <select value={caseName} onChange={(e) => setCaseName(e.target.value)}>
            {(program?.cases ?? []).map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </label>
        <label>Repeats
          <input type="number" min={1} max={100} value={repeats} onChange={(e) => setRepeats(Number(e.target.value))} />
        </label>
        <button onClick={bench} disabled={busy || !selected}>{busy ? "Measuring…" : "Run benchmark"}</button>
      </div>
      <ErrorBox error={error} />
      <div className="split">
        <div className="panel">
          <table>
            <thead><tr><th>When (UTC)</th><th>Program / case</th><th>Passed</th><th>Median (s)</th></tr></thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.id} className="clickable" onClick={() => open(h.id)}>
                  <td>{h.created_at}</td>
                  <td>{h.program_id} / {h.case_name}</td>
                  <td>{h.all_passed ? "yes" : "no"}</td>
                  <td>{fmt(h.wall_median_s)}</td>
                </tr>
              ))}
              {history.length === 0 && <tr><td colSpan={4} className="muted">No benchmarks yet.</td></tr>}
            </tbody>
          </table>
        </div>
        <div className="panel">
          {record ? <BenchmarkDetail record={record} /> : <p className="muted">Select a benchmark or run one.</p>}
        </div>
      </div>
    </section>
  );
}

function BenchmarkDetail({ record }: { record: BenchmarkRecord }) {
  const s = record.summary;
  return (
    <>
      <h2>Benchmark {record.id.slice(0, 8)}</h2>
      <p className="muted">{record.config.program_id} / {record.config.case_name} · {record.created_at}</p>
      <div className="cards">
        <div className="card"><span>Median wall</span><strong>{fmt(s.wall_median_s)} s</strong></div>
        <div className="card"><span>Min wall</span><strong>{fmt(s.wall_min_s)} s</strong></div>
        <div className="card"><span>Std dev</span><strong>{fmt(s.wall_stdev_s)} s</strong></div>
        <div className="card"><span>Samples</span><strong>{s.samples}</strong></div>
      </div>
      {record.notes.map((n) => <p className="muted" key={n}>Note: {n}</p>)}
      <table>
        <thead><tr><th>#</th><th>Status</th><th>Passed</th><th>Wall (s)</th><th>CPU (s)</th><th>Steps</th></tr></thead>
        <tbody>
          {record.samples.map((x) => (
            <tr key={x.index}>
              <td>{x.index}</td><td>{x.status}</td><td>{x.passed ? "yes" : "no"}</td>
              <td>{fmt(x.wall_time_s)}</td><td>{fmt(x.cpu_time_s)}</td><td>{x.steps ?? "unavailable"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3>Environment</h3>
      <pre className="code">{JSON.stringify(record.environment, null, 2)}</pre>
      <div className="row">
        <a href={`/api/benchmarks/${record.id}/export?fmt=json`} download>Export JSON</a>
        <a href={`/api/benchmarks/${record.id}/export?fmt=csv`} download>Export CSV</a>
      </div>
    </>
  );
}

function Experiments({ programs }: { programs: ProgramSummary[] }) {
  const [items, setItems] = useState<Experiment[]>([]);
  const [title, setTitle] = useState("");
  const [programId, setProgramId] = useState(programs[0]?.id ?? "");
  const [hypothesis, setHypothesis] = useState("");
  const [observations, setObservations] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = () => api.experiments().then(setItems).catch((e: Error) => setError(e.message));
  useEffect(() => { load(); }, []);
  useEffect(() => { if (!programId && programs[0]) setProgramId(programs[0].id); }, [programs, programId]);

  async function save(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api.createExperiment({ title, program_id: programId, hypothesis, observations, benchmark_id: null });
      setTitle(""); setHypothesis(""); setObservations("");
      load();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <section>
      <h1>Research experiment records</h1>
      <form className="panel" onSubmit={save}>
        <div className="row">
          <label>Title<input value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={200} /></label>
          <label>Program
            <select value={programId} onChange={(e) => setProgramId(e.target.value)}>
              {programs.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
            </select>
          </label>
        </div>
        <label>Hypothesis<textarea rows={2} value={hypothesis} onChange={(e) => setHypothesis(e.target.value)} /></label>
        <label>Observations<textarea rows={3} value={observations} onChange={(e) => setObservations(e.target.value)} /></label>
        <button type="submit" disabled={!title.trim()}>Save record</button>
      </form>
      <ErrorBox error={error} />
      {items.map((x) => (
        <div className="panel" key={x.id}>
          <h3>{x.title}</h3>
          <p className="muted">#{x.id} · {x.program_id} · {x.created_at}</p>
          {x.hypothesis && <p><strong>Hypothesis:</strong> {x.hypothesis}</p>}
          {x.observations && <p><strong>Observations:</strong> {x.observations}</p>}
        </div>
      ))}
    </section>
  );
}

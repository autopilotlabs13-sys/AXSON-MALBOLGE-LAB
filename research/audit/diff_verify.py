"""Table audit and differential testing against the original C interpreter.

Parses tables directly from orig_malbolge.c, checks them against
malbolge_lab.core, then runs random valid programs through both the
instrumented original (instr_malbolge) and the Python implementation.
"""
from __future__ import annotations
import json, random, re, subprocess, sys
from pathlib import Path
from malbolge_lab import core

HERE = Path(__file__).parent  # run inside research/audit/work (see run_audit.sh)
SRC = (HERE / "orig_malbolge.c").read_text(encoding="latin-1")
results: dict[str, object] = {}


def c_string_block(name: str) -> str:
    start = SRC.index(f"const char {name}[] =")
    end = SRC.index("int main", start) if name == "xlat2" else SRC.index("const char xlat2", start)
    parts = re.findall(r'"((?:[^"\\]|\\.)*)"', SRC[start:end])
    joined = "".join(parts)
    return joined.replace("\\\\", "\x00").replace('\\"', '"').replace("\x00", "\\")


xlat1 = c_string_block("xlat1")
xlat2 = c_string_block("xlat2")
results["table_lengths"] = [len(xlat1), len(xlat2)]
results["xlat2_matches_core"] = xlat2 == core._XLAT_TRANSLATED
results["xlat1_is_permutation"] = sorted(xlat1) == sorted(chr(c) for c in range(33, 127))

# crazy table o[9][9] and p9
o_start = SRC.index("static const unsigned short o[9][9]")
o_block = SRC[o_start: SRC.index("};", o_start)]
o = [[int(x) for x in row.split(",") if x.strip()] for row in re.findall(r"\{([^{}]*)\}", o_block)]
assert len(o) == 9 and all(len(r) == 9 for r in o), "parse o table"


def orig_op(x: int, y: int) -> int:  # transcription of op() from the C source
    p9 = [1, 9, 81, 729, 6561]
    return sum(o[y // p9[j] % 9][x // p9[j] % 9] * p9[j] for j in range(5))


rng = random.Random(20261231)
mism = 0
for _ in range(20000):
    x, y = rng.randrange(59049), rng.randrange(59049)
    if orig_op(x, y) != core.crazy(x, y):
        mism += 1
results["crazy_mismatches_of_20000_random_pairs"] = mism

# opcode mapping: orig dispatches on xlat1[(v-33+c)%94]; implementation on (v+c)%94 = N
expected = {4: "i", 5: "<", 23: "/", 39: "*", 40: "j", 62: "p", 68: "o", 81: "v"}
mapping_ok = all(xlat1[(N - 33) % 94] == ch for N, ch in expected.items())
results["opcode_mapping_matches_orig_switch"] = mapping_ok
results["defined_ops_equal_orig_set"] = sorted(
    N for N in range(94) if xlat1[(N - 33) % 94] in "ji*p</vo"
) == sorted(core.DEFINED_OPS)

# source validation equivalence over all characters and all positions mod 94
val_ok = True
for v in range(33, 127):
    for i in range(94):
        orig_accepts = xlat1[(v - 33 + i) % 94] in "ji*p</vo"
        mine_accepts = (v + i) % 94 in core.DEFINED_OPS
        if orig_accepts != mine_accepts:
            val_ok = False
results["source_validation_equivalent_all_chars_positions"] = val_ok

# ---- differential runs -------------------------------------------------
LIMIT = 5000


def run_orig(src_text: str, stdin: bytes) -> dict:
    path = HERE / "_case.mb"
    path.write_bytes(src_text.encode("latin-1"))
    p = subprocess.run([str(HERE / "instr_malbolge"), str(path), str(LIMIT)],
                       input=stdin, capture_output=True, timeout=20)
    err = p.stderr.decode("latin-1").strip()
    status = {"HALT": "halt", "STEPLIMIT": "step_limit", "INVALID": "fault"}.get(err.split(" ")[0], "other")
    if p.returncode == 1:
        status = "syntax_error"
    fields = dict(re.findall(r"(\w+)=(\d+)", err))
    return {"status": status, "output": p.stdout, "exit": p.returncode,
            "steps": int(fields["steps"]) if "steps" in fields else None,
            "a": int(fields["a"]) if "a" in fields else None,
            "c": int(fields["c"]) if "c" in fields else None,
            "d": int(fields["d"]) if "d" in fields else None}


def run_mine(src_text: str, stdin: bytes) -> dict:
    try:
        r = core.run(src_text, stdin, max_steps=LIMIT)
    except core.MalbolgeSyntaxError:
        return {"status": "syntax_error", "output": b"", "steps": None, "a": None, "c": None, "d": None}
    return {"status": {"halt": "halt", "step_limit": "step_limit", "fault": "fault"}[r.stop_reason],
            "output": r.output, "steps": r.steps, "a": r.final_a, "c": r.final_c, "d": r.final_d}


def valid_random_program(rng: random.Random) -> str:
    n = rng.randrange(2, 13)
    chars = []
    for i in range(n):
        if rng.random() < 0.1:  # non-graphic byte: stored unchecked by the original
            chars.append(chr(rng.choice([b for b in range(256) if not (33 <= b <= 126) and b not in (9, 10, 11, 12, 13, 32)])))
            continue
        choices = [c for c in range(33, 127) if (c - 33 + i) % 94 in {xlat1.index(ch) for ch in "ji*p</vo"}]
        chars.append(chr(rng.choice(choices)))
    return "".join(chars)


def compare(name: str, src_text: str, stdin: bytes) -> str | None:
    a, b = run_orig(src_text, stdin), run_mine(src_text, stdin)
    diffs = [k for k in ("status", "output", "steps", "a", "c", "d") if a[k] != b[k]]
    if diffs:
        return f"{name}: {diffs} orig={ {k: a[k] for k in diffs} } mine={ {k: b[k] for k in diffs} } src={src_text!r}"
    return None


fixed = {
    "hello": ((HERE / "hello.mb").read_text(encoding="latin-1"), b""),
    "cat_abc": ((HERE / "cat.mb").read_text(encoding="latin-1"), b"abc"),
    "copy_mal_abc": ((HERE / "copy.mal").read_text(encoding="latin-1"), b"abc"),
    "nop_mal": ((HERE / "nop.mal").read_text(encoding="latin-1"), b""),
    "answer_mal": ((HERE / "answer.mal").read_text(encoding="latin-1"), b""),
}
fixed_report = {}
for name, (text, stdin) in fixed.items():
    d = compare(name, text, stdin)
    fixed_report[name] = "agree" if d is None else d
results["fixed_programs"] = fixed_report

fuzz_rng = random.Random(7)
fuzz_diffs: list[str] = []
N_FUZZ = 400
statuses: dict[str, int] = {}
for k in range(N_FUZZ):
    text = valid_random_program(fuzz_rng)
    stdin = bytes(fuzz_rng.randrange(32, 127) for _ in range(fuzz_rng.randrange(0, 6)))
    b = run_mine(text, stdin)
    statuses[b["status"]] = statuses.get(b["status"], 0) + 1
    d = compare(f"fuzz{k}", text, stdin)
    if d:
        fuzz_diffs.append(d)
results["fuzz_programs"] = N_FUZZ
results["fuzz_status_distribution_mine"] = statuses
results["fuzz_disagreements"] = len(fuzz_diffs)
results["fuzz_first_disagreements"] = fuzz_diffs[:5]
(HERE / "diff_results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(results, indent=2, ensure_ascii=False))

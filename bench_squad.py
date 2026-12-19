#!/usr/bin/env python3
"""Squad bench: many variants vs wave15 (main.py) vs null, one runner, one run.

Why a loop in ONE job instead of a matrix of jobs: net times are ~2.3 ms
(dev) / ~10 ms (final64); runner-to-runner variance would swamp the deltas.
Here every entity is measured interleaved in the same rounds on the same
container, so the paired per-round delta vs wave15 (null cancels out) is the
decision metric. A matrix is still available via --shard/--shards for very
large squads; each shard re-measures wave15+null so its deltas stay paired.

Variant contract: drop a standalone solver at variants/<name>.py honouring
MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR exactly like main.py. Do not edit
main.py (frozen wave15 baseline, sha ef8d3d3e...).

Timed rounds interleave per input file (entity order rotates per file,
reversed on odd rounds) so slow runner drift hits all entities alike;
absolute nets still vary run to run, only the paired delta is comparable. Reported: trimmed mean (drop k=min/max each side,
k = max(1, rounds//5)) of net cpu (gross - same-round null) and of the
paired delta vs wave15. Correctness (exact bytes, rc 0, empty stdout/stderr)
is checked in a warmup pass; failing variants are reported FAIL and skipped
in timing so one broken variant cannot kill the squad run.
"""
import argparse, fnmatch, hashlib, json, os, platform, resource, shutil
import statistics, subprocess, sys, tempfile, time

SETS = {"dev": "testdata/dev", "final64": "testdata/final64",
        "ds64": "testdata/final64", "final": "testdata/final64"}


def cpu_children():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def trimmed(xs):
    s = sorted(xs)
    k = max(1, len(s) // 5) if len(s) >= 3 else 0
    core = s[k:len(s) - k] if k else s
    return sum(core) / len(core)


def prepare_set(path):
    files = []
    for f in sorted(os.listdir(path)):
        if not f.endswith(".in"):
            continue
        root = tempfile.mkdtemp(prefix="squad-")
        idir, odir = os.path.join(root, "in"), os.path.join(root, "out")
        os.makedirs(idir); os.makedirs(odir)
        shutil.copy(os.path.join(path, f), os.path.join(idir, f))
        files.append({
            "name": f, "expected": open(os.path.join(path, f[:-3] + ".out"), "rb").read(),
            "out": os.path.join(odir, f[:-3] + ".out"),
            "env": {**os.environ, "MAKEFUN_INPUT_DIR": idir, "MAKEFUN_OUTPUT_DIR": odir},
        })
    return files


def run_one(bot, f, check, timeout):
    """One invocation on one input file; returns (cpu_ms, wall_ms, error|None)."""
    if os.path.exists(f["out"]):
        os.unlink(f["out"])
    c0, t0 = cpu_children(), time.perf_counter()
    try:
        p = subprocess.run([sys.executable, "-P", "-s", bot], env=f["env"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=timeout)
        rc, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        rc, out, err = "timeout", b"", b""
    wall = (time.perf_counter() - t0) * 1000
    cpu = (cpu_children() - c0) * 1000
    error = None
    if check:
        got = open(f["out"], "rb").read() if os.path.exists(f["out"]) else b""
        if got != f["expected"] or rc != 0 or out or err:
            error = (f"{f['name']}: rc={rc} stdout={out[:120]!r} "
                     f"stderr={err[:200]!r} out_match={got == f['expected']}")
    return cpu, wall, error


def run_set(bot, files, check, timeout):
    """One pass over a set; returns (cpu_ms, wall_ms, errors)."""
    tot_cpu = tot_wall = 0.0
    errors = []
    for f in files:
        c, w, e = run_one(bot, f, check, timeout)
        tot_cpu += c; tot_wall += w
        if e:
            errors.append(e)
    return tot_cpu, tot_wall, errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=11)
    ap.add_argument("--sets", default="dev,final64")
    ap.add_argument("--only", default="", help="comma list of variant names/globs")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--shards", type=int, default=1)
    ap.add_argument("--timeout", type=float, default=10.0, help="per input file, seconds")
    ap.add_argument("--no-aa", action="store_true", help="skip A/A control (main.py twice)")
    ap.add_argument("--out", default="bench-results.json")
    a = ap.parse_args()
    if a.rounds < 3:
        ap.error("--rounds must be >= 3 for a trimmed mean")
    set_names = []
    for s in a.sets.split(","):
        s = s.strip()
        if s and s not in set_names:
            if s not in SETS:
                ap.error(f"unknown set {s!r} (dev, final64)")
            set_names.append("final64" if s in ("ds64", "final") else s)

    variants = []
    if os.path.isdir("variants"):
        variants = sorted(f[:-3] for f in os.listdir("variants") if f.endswith(".py"))
    if a.only:
        pats = [p.strip() for p in a.only.split(",") if p.strip()]
        variants = [v for v in variants
                    if any(fnmatch.fnmatch(v, p) or fnmatch.fnmatch(v + ".py", p) for p in pats)]
    if a.shards > 1:
        variants = variants[a.shard::a.shards]

    null_py = os.path.join(tempfile.mkdtemp(prefix="squad-null-"), "null.py")
    open(null_py, "w").write("pass\n")
    entities = [("wave15", "main.py", "baseline")]
    if not a.no_aa:
        entities.append(("aa-wave15", "main.py", "aa-control"))
    entities += [(v, f"variants/{v}.py", "variant") for v in variants]
    entities.append(("null", null_py, "null"))

    data = {s: prepare_set(SETS[s]) for s in set_names}
    print(f"python {platform.python_version()} {platform.machine()} rounds={a.rounds} "
          f"sets={ {s: len(data[s]) for s in set_names} } shard={a.shard}/{a.shards} "
          f"entities={[e[0] for e in entities]}", flush=True)
    if not variants:
        print("NOTE: no variants/*.py matched; benching wave15 vs aa vs null only.")

    # Warmup + correctness; failures are excluded from timing, not fatal.
    exact, errors = {}, {}
    for name, bot, kind in entities:
        if kind == "null":
            exact[name] = True
            continue
        errs = []
        for s in set_names:
            _, _, e = run_set(bot, data[s], check=True, timeout=a.timeout)
            errs += [f"{s}/{x}" for x in e]
        exact[name] = not errs
        errors[name] = errs[:5]
        print(f"warmup {name}: {'exact' if exact[name] else 'FAIL ' + str(errs[:2])}", flush=True)
    if not exact["wave15"]:
        print("FATAL: wave15 baseline failed correctness; testdata/harness broken.")
        return 2

    active = [e for e in entities if exact[e[0]]]
    gross = {e[0]: {s: [] for s in set_names} for e in active}       # cpu ms
    gross_wall = {e[0]: {s: [] for s in set_names} for e in active}
    for r in range(a.rounds):
        # Interleave per input file (entity order rotates per file, reversed
        # on odd rounds) so every entity's files are spread across the whole
        # round and slow runner drift hits all entities alike.
        acc = {e[0]: {s: [0.0, 0.0] for s in set_names} for e in active}
        for s in set_names:
            for fi, f in enumerate(data[s]):
                k = (r + fi) % len(active)
                order = active[k:] + active[:k]
                if r % 2:
                    order = order[::-1]
                for name, bot, _ in order:
                    c, w, _ = run_one(bot, f, check=False, timeout=a.timeout)
                    acc[name][s][0] += c; acc[name][s][1] += w
        for name, _, _ in active:
            for s in set_names:
                gross[name][s].append(round(acc[name][s][0], 3))
                gross_wall[name][s].append(round(acc[name][s][1], 3))
        print(f"round {r + 1}/{a.rounds} done", flush=True)

    rows = []
    for name, bot, kind in entities:
        row = {"name": name, "kind": kind, "exact": exact[name], "errors": errors.get(name, []),
               "sha256_12": hashlib.sha256(open(bot, "rb").read()).hexdigest()[:12]
               if kind != "null" else None, "sets": {}}
        if exact[name] and kind != "null":
            for s in set_names:
                net = [round(g - n, 3) for g, n in zip(gross[name][s], gross["null"][s])]
                delta = [round(g - b, 3) for g, b in zip(gross[name][s], gross["wave15"][s])]
                row["sets"][s] = {
                    "gross_cpu_ms": gross[name][s], "net_cpu_ms": net, "delta_vs_wave15_ms": delta,
                    "trimmed_net_cpu_ms": round(trimmed(net), 3),
                    "trimmed_delta_vs_wave15_ms": round(trimmed(delta), 3),
                    "median_net_cpu_ms": round(statistics.median(net), 3),
                    "min_net_cpu_ms": min(net),
                    "trimmed_gross_wall_ms": round(trimmed(gross_wall[name][s]), 3),
                }
            row["trimmed_net_sum_ms"] = round(
                sum(row["sets"][s]["trimmed_net_cpu_ms"] for s in set_names), 3)
            row["trimmed_delta_sum_ms"] = round(
                sum(row["sets"][s]["trimmed_delta_vs_wave15_ms"] for s in set_names), 3)
        rows.append(row)
    rows.sort(key=lambda r: (r["kind"] == "null", not r["exact"], r.get("trimmed_net_sum_ms", 1e18)))

    hdr = ["rank", "variant", "exact"] + \
          [f"{s} net" for s in set_names] + [f"d {s}" for s in set_names] + \
          ["sum net", "d sum", "sha"]
    lines = ["| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
    for i, r in enumerate([r for r in rows if r["kind"] != "null"], 1):
        if r["exact"] and r["sets"]:
            cells = [str(i), r["name"], "yes"] + \
                    [f"{r['sets'][s]['trimmed_net_cpu_ms']:.3f}" for s in set_names] + \
                    [f"{r['sets'][s]['trimmed_delta_vs_wave15_ms']:+.3f}" for s in set_names] + \
                    [f"{r['trimmed_net_sum_ms']:.3f}", f"{r['trimmed_delta_sum_ms']:+.3f}",
                     r["sha256_12"]]
        else:
            cells = [str(i), r["name"], "FAIL"] + ["-"] * (2 * len(set_names) + 2) + [r["sha256_12"] or "-"]
        lines.append("| " + " | ".join(cells) + " |")
    table = "\n".join(lines)
    null_note = {s: round(trimmed(gross["null"][s]), 3) for s in set_names}
    print(f"\ntrimmed net cpu ms (gross - same-round null; null trimmed gross {null_note}); "
          f"d = paired trimmed delta vs wave15, negative = faster\n{table}")
    for r in rows:
        if not r["exact"]:
            print(f"FAIL {r['name']}: {r['errors']}")

    result = {"meta": {"python": platform.python_version(), "machine": platform.machine(),
                       "rounds": a.rounds, "sets": set_names, "shard": a.shard,
                       "shards": a.shards, "commit": os.environ.get("GITHUB_SHA"),
                       "null_trimmed_gross_cpu_ms": null_note},
              "rows": rows}
    with open(a.out, "w") as fh:
        json.dump(result, fh, indent=1)
    print("RESULT_JSON", json.dumps(result))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write(f"## Squad bench (rounds={a.rounds}, shard {a.shard}/{a.shards})\n\n"
                     f"Trimmed net cpu ms; `d` = paired delta vs wave15 (negative = faster). "
                     f"Null trimmed gross: {null_note}\n\n{table}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

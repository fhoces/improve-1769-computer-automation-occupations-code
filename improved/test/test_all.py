"""Tests of the build on made-up files (T1 to T7 of the choices fixed before any run). python3 test/test_all.py
Writes test/test-results.txt. Each planted error must make a check fail; the clean run must pass every check."""
import importlib
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "code"))
import pipeline  # noqa: E402
import settings as S  # noqa: E402

lines = []


def report(name, ok, a, b):
    lines.append(f"{'passed' if ok else 'FAILED'}\t{name}\t{a}\t{b}")
    return ok


def truth_wls(t, with_off):
    """Our own WLS on the designed values (numpy lstsq on sqrt-weighted rows), independent of pipeline.wls."""
    occs = np.array(t["occs"])
    keep = occs != t["dropped_no_1984"]
    if with_off:
        keep &= ~np.isin(occs, t["no_offshore"])
    U, off, g, w = (np.array(t[k])[keep] for k in ("U", "off", "g", "H0"))
    X = np.column_stack([np.ones(keep.sum()), U] + ([off] if with_off else []))
    sw = np.sqrt(w)
    b = np.linalg.lstsq(X * sw[:, None], g * sw, rcond=None)[0]
    mean_u = np.average(U, weights=w)
    return b[1], mean_u, b[1] * mean_u, int(keep.sum())


def fresh():
    importlib.reload(S)
    importlib.reload(pipeline)


def checks(inputs, t, label=""):
    """The checks that guard the build; returns True when all pass."""
    res, info = pipeline.run(inputs)
    ok = True
    occs = t["occs"]
    h = info["hours"].reindex(occs)
    ok &= report(f"{label}T2/T4 hours 1980 by occupation equal the design", np.allclose(h[1980].values, t["H0"], rtol=1e-9),
                 f"{h[1980].sum():.6e}", f"{sum(t['H0']):.6e}")
    ok &= report(f"{label}T2/T4 hours 2013 by occupation equal the design", np.allclose(h[2013].values, t["H2013"], rtol=1e-9),
                 f"{h[2013].sum():.6e}", f"{sum(t['H2013']):.6e}")
    ok &= report(f"{label}C2 unbalanced occupation left out", t["unbalanced"] not in info["hours"].index, info["panel_n"], len(occs))
    d = info["data"].reindex(occs)
    ok &= report(f"{label}T5 growth equals the design", np.allclose(d["growth"].values, t["g"], atol=1e-9),
                 f"{d['growth'].mean():.6f}", f"{np.mean(t['g']):.6f}")
    keep = np.array(occs) != t["dropped_no_1984"]
    ok &= report(f"{label}T3 computer use equals the footnote-31 design", np.allclose(d["U"].values[keep], np.array(t["U"])[keep], atol=1e-9),
                 f"{np.nanmean(d['U']):.6f}", f"{np.mean(np.array(t['U'])[keep]):.6f}")
    for col, wo in ((1, False), (2, True)):
        b, m, c, n = truth_wls(t, wo)
        r = res[col]
        ok &= report(f"{label}T1 column {col} coefficient equals our own WLS on the design", abs(r["coef_U"] - b) < 1e-6, f"{r['coef_U']:.6f}", f"{b:.6f}")
        ok &= report(f"{label}T1 column {col} contribution", abs(r["contribution"] - c) < 1e-6, f"{r['contribution']:.6f}", f"{c:.6f}")
        ok &= report(f"{label}T1 column {col} N", r["N"] == n, r["N"], n)
    ok &= report(f"{label}T1 column 2 coefficient near the true 3.0 (noise s.d. 0.4)", abs(res[2]["coef_U"] - 3.0) < 3 * res[2]["se_U"],
                 f"{res[2]['coef_U']:.4f} ({res[2]['se_U']:.4f})", "3.0")
    return ok


def main():
    xw = os.path.join(ROOT, "inputs", "crosswalks")
    if not all(os.path.exists(os.path.join(xw, f"occ{s}_occ1990dd.zip")) for s in (1980, 1990, 2000, 2010)):
        raise SystemExit("STOP: place the four Dorn crosswalk zip files (occ1980, occ1990, occ2000, occ2010 to occ1990dd, from ddorn.net) in inputs/crosswalks/")
    tmp = tempfile.mkdtemp(prefix="fake1769-")
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "make_fake.py"), os.path.join(ROOT, "inputs", "crosswalks"), tmp], check=True)
    t = json.load(open(os.path.join(tmp, "truth.json")))

    clean = checks(tmp, t, "clean: ")
    planted = {}

    fresh(); S.AGE_MAX = 99
    planted["T4 ages 65 and over kept"] = checks(tmp, t, "planted T4: ")
    fresh(); S.INCLUDE_DC = True
    planted["T4b District of Columbia kept"] = checks(tmp, t, "planted T4b: ")
    fresh(); S.GROWTH = "compound"
    planted["T5 compound growth instead of log"] = checks(tmp, t, "planted T5: ")
    fresh(); S.COMPUTER_USE = "simple"
    planted["T3 no 1984 rebasing"] = checks(tmp, t, "planted T3: ")
    fresh(); S.WEIGHT = "end"
    planted["W weight by 2013 hours instead of 1980"] = checks(tmp, t, "planted weight: ")
    fresh()
    orig = pipeline.occupation_hours
    def persons(df, year, xw, wm, log):
        df = df.copy(); df["UHRSWORK"] = 1; df["WKSWORK1"] = 1; df["WKSWORK2"] = 1
        return orig(df, year, xw, {k: 1 for k in wm}, log)
    pipeline.occupation_hours = persons
    planted["T2 weight by persons instead of hours"] = checks(tmp, t, "planted T2: ")
    fresh()

    for name, passed in planted.items():
        report(f"planted error caught: {name}", not passed, "checks failed" if not passed else "checks passed", "must fail")

    os.remove(os.path.join(tmp, "offshore", "offshorability.csv"))
    try:
        pipeline.run(tmp)
        report("T6 missing input stops", False, "ran", "stop")
    except SystemExit as e:
        report("T6 missing input stops", "input missing" in str(e), str(e)[:60], "STOP: input missing")

    # T7: the only step that runs on printed values (Table 2, page 42): contribution = coefficient x mean use
    report("T7 printed 3.05 x .41 rounds to printed 1.25", round(3.05 * 0.41, 2) == 1.25, round(3.05 * 0.41, 4), 1.25)
    report("T7 printed .31 x .41 rounds to printed s.e. .13", round(0.31 * 0.41, 2) == 0.13, round(0.31 * 0.41, 4), 0.13)
    report("T7 printed 1.70 x .42 against printed .72 (inputs rounded)", abs(1.70 * 0.42 - 0.72) < 0.01, round(1.70 * 0.42, 4), 0.72)

    main_ok = [l for l in lines if l.startswith("FAILED") and not l.split("\t")[1].startswith("planted")]
    caught = [l for l in lines if l.split("\t")[1].startswith("planted error caught")]
    with open(os.path.join(HERE, "test-results.txt"), "w") as f:
        f.write("result\tcheck\tours\texpected\n" + "\n".join(lines) + "\n")
    summary = [l for l in lines if not l.split("\t")[1].startswith("planted ")]
    print("\n".join(summary))
    bad = [l for l in summary if l.startswith("FAILED")]
    print(f"\nclean run all passed: {clean}; planted errors caught: {sum(l.startswith('passed') for l in caught)} of {len(caught)}; other failures: {len(bad)}")
    sys.exit(0 if clean and not bad else 1)


if __name__ == "__main__":
    main()

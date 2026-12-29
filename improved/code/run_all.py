"""One command: python3 code/run_all.py <inputs folder> [<out folder>]
Builds Table 2, columns 1 and 2, of Bessen (2016) from person records, with the choices in code/settings.py."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pipeline  # noqa: E402
import settings as S  # noqa: E402


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: python3 code/run_all.py <inputs folder> [<out folder>]")
    inputs = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
    os.makedirs(out, exist_ok=True)
    res, info = pipeline.run(inputs)

    with open(os.path.join(out, "results.tsv"), "w") as f:
        keys = ["coef_U", "se_U", "coef_off", "se_off", "adj_r2", "N", "mean_U", "contribution", "se_contribution"]
        f.write("column\t" + "\t".join(keys) + "\n")
        for c, r in res.items():
            f.write(f"{c}\t" + "\t".join(f"{r[k]:.6f}" if k != "N" else str(r[k]) for k in keys) + "\n")
        f.write(f"# weighted mean growth of hours, percent a year: {info['mean_growth']:.6f}; occupations in the balanced panel: {info['panel_n']}\n")

    d = info["data"]
    checks = []
    def chk(name, ok, a="", b=""):
        checks.append(f"{'passed' if ok else 'FAILED'}\t{name}\t{a}\t{b}")
    chk("computer use between 0 and 1", bool(d["U"].dropna().between(0, 1).all()), d["U"].min(), d["U"].max())
    chk("growth finite for every panel occupation", bool(np.isfinite(d["growth"]).all()), int(np.isfinite(d["growth"]).sum()), len(d))
    chk("N column 2 <= N column 1 <= panel", res[2]["N"] <= res[1]["N"] <= info["panel_n"], f"{res[2]['N']}<={res[1]['N']}", info["panel_n"])
    chk("contribution = coefficient x mean use (col 2)", abs(res[2]["contribution"] - res[2]["coef_U"] * res[2]["mean_U"]) < 1e-12,
        res[2]["contribution"], res[2]["coef_U"] * res[2]["mean_U"])
    chk("weeks of 2013 intervals rise with the interval", all(np.diff([info["weeks_map"][k] for k in sorted(info["weeks_map"])]) > 0),
        [round(info["weeks_map"][k], 2) for k in sorted(info["weeks_map"])], "")
    with open(os.path.join(out, "checks.txt"), "w") as f:
        f.write("result\tcheck\tvalue\tcompared with\n" + "\n".join(checks) + "\n# log\n" + "\n".join("# " + l for l in info["log"]) + "\n")

    choices = [
        ("C1", "occupation system", "occ1990dd (Dorn) stand-in", "page 18: Meyer and Osborne codes, some further combined (not printed)"),
        ("C2", "balanced panel", f"all four years: {S.BALANCED_ALL_YEARS}", "page 18"),
        ("C3", "growth formula", f"{S.GROWTH}, {S.GROWTH_START} to {S.GROWTH_END}", "equation (6); Table 2 header"),
        ("C4", "hours of an occupation", "sum PERWT x UHRSWORK x weeks", "Table 2: hours worked"),
        ("C5", "weeks in 2013", f"interval means from {S.WEEKS_2013_FROM_YEAR}", "footnote 28"),
        ("C6", "sample", f"age {S.AGE_MIN}-{S.AGE_MAX}, wage and salary, no unpaid family, no institutions, DC included: {S.INCLUDE_DC}", "page 18"),
        ("C7", "regression weight", f"hours, {S.WEIGHT}", "Table 2 note"),
        ("C8", "computer use", S.COMPUTER_USE, "page 19 and footnote 31"),
        ("C9", "no 1984 CPS workers", "occupation dropped", "footnote 31 (not stated)"),
        ("C10", "mean for the contribution", f"weighted by the regression weight: {S.MEAN_WEIGHTED}", "Table 2 (not stated)"),
        ("C11", "standard errors col 2", "ordinary WLS", "Table 2 note"),
        ("C13", "extra combining of occupations", str(S.EXTRA_COMBINE_FILE), "page 18 (not printed)"),
        ("C14", "1990 census sample", "5 percent sample (the 1 percent sample is not offered free); 1990 enters only the balanced-panel rule",
         "page 18: 1% samples"),
        ("C15", "workforce in footnote 31", "weighted employed respondents to the computer question with a civilian occupation code",
         "footnote 31: total workforce (not defined)"),
    ]
    with open(os.path.join(out, "choices.tsv"), "w") as f:
        f.write("id\tchoice\tvalue\tplace in the paper\n")
        for c in choices:
            f.write("\t".join(c) + "\n")
    print(open(os.path.join(out, "results.tsv")).read())
    print("\n".join(checks))
    if any(c.startswith("FAILED") for c in checks):
        sys.exit(1)


if __name__ == "__main__":
    main()

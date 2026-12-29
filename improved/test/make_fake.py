"""Made-up inputs in the layouts named in code/settings.py, with a known truth. Never real data.
python3 test/make_fake.py <crosswalks folder> <out inputs folder>
Census files mimic IPUMS USA extracts (column names and order, zero hours for non-workers, WKSWORK1 blank in 2013, records that the
sample rules must drop, with large weights so that a missing rule shows). CPS files mimic a person file of a computer supplement."""
import io
import json
import os
import shutil
import sys
import zipfile

import numpy as np
import pandas as pd

YEARS = [1980, 1990, 2000, 2013]
SYS = {1980: 1980, 1990: 1990, 2000: 2000, 2013: 2010, 1984: 1980, 1989: 1980, 1993: 1990, 1997: 1990}


def xwalk(folder, s):
    with zipfile.ZipFile(os.path.join(folder, f"occ{s}_occ1990dd.zip")) as z:
        n = [n for n in z.namelist() if n.endswith(".dta") and not n.startswith("__MACOSX")][0]
        return pd.read_stata(io.BytesIO(z.read(n)), convert_categoricals=False).dropna().astype(int)


def main(xfolder, out, seed=1769, n_occ=60):
    rng = np.random.default_rng(seed)
    xw = {s: xwalk(xfolder, s) for s in (1980, 1990, 2000, 2010)}
    common = set.intersection(*[set(d.occ1990dd[d.occ1990dd < 900]) for d in xw.values()])
    occs = sorted(rng.choice(sorted(common), n_occ + 1, replace=False))
    unbalanced, occs = occs[-1], occs[:-1]            # this one is missing in 1990: must leave the panel
    native = {s: {o: int(xw[s][xw[s].occ1990dd == o].occ.iloc[0]) for o in occs + [unbalanced]} for s in xw}
    military = {s: int(xw[s][xw[s].occ1990dd >= 900].occ.iloc[0]) if (xw[s].occ1990dd >= 900).any() else None for s in xw}

    U = rng.uniform(0.05, 0.9, n_occ)                 # true rebased computer use (set through CPS counts below)
    off = 0.8 * (U - U.mean()) + rng.normal(0, 0.5, n_occ)
    g = 0.5 + 3.0 * U - 2.0 * off + rng.normal(0, 0.4, n_occ)   # percent a year, log growth
    H0 = np.exp(rng.normal(np.log(2e8), 1.0, n_occ))  # weighted hours 1980
    H = {t: H0 * np.exp(g * (t - 1980) / 100) for t in YEARS}

    os.makedirs(os.path.join(out, "census"), exist_ok=True)
    cols = ["YEAR", "STATEFIP", "GQ", "PERWT", "AGE", "CLASSWKR", "CLASSWKRD", "OCC", "WKSWORK1", "WKSWORK2", "UHRSWORK"]
    week_2013_cat6 = 52.0                              # every 2000 worker in interval 6 works 52 weeks, so the 2013 mean is 52
    for t in YEARS:
        s = SYS[t]
        rows = []
        for i, o in enumerate(occs):
            k = 20
            for j in range(k):
                hrs = 40
                wk = 52
                perwt = H[t][i] / (k * hrs * wk)
                rows.append([t, 6 if j % 2 else 36, 1, perwt, 25 + j, 2, 22, native[s][o], wk, 6, hrs])
            # records the rules must drop, large weights
            big = H[t][i] / (40 * 52)
            rows.append([t, 6, 1, big, 70, 2, 22, native[s][o], 52, 6, 40])          # age 70
            rows.append([t, 6, 1, big, 40, 1, 13, native[s][o], 52, 6, 40])          # self-employed
            rows.append([t, 6, 1, big, 40, 2, 29, native[s][o], 52, 6, 40])          # unpaid family
            rows.append([t, 6, 3, big, 40, 2, 22, native[s][o], 52, 6, 40])          # institution
            rows.append([t, 11, 1, big, 40, 2, 22, native[s][o], 52, 6, 40])         # District of Columbia
            rows.append([t, 6, 1, 50.0, 30, 2, 22, native[s][o], 0, 0, 0])            # did not work: zero hours
        if t != 1990:
            for j in range(20):
                rows.append([t, 6, 1, 5e5, 30, 2, 22, native[s][unbalanced], 52, 6, 40])
        if military[s] is not None:
            rows.append([t, 6, 1, 1e6, 30, 2, 22, military[s], 52, 6, 40])
        if t == 2000:                                  # tiny weights so every weeks interval exists; means 7, 20, 33, 44, 48.5
            for wk in (7, 20, 33, 44, 48, 49):
                rows.append([t, 6, 1, 1e-9, 30, 2, 22, native[s][occs[0]], wk, 0, 40])
        df = pd.DataFrame(rows, columns=cols)
        if t == 2013:
            df["WKSWORK1"] = np.nan                   # 2013 reports intervals only
        else:
            df["WKSWORK2"] = pd.cut(df["WKSWORK1"], [-1, 0, 13, 26, 39, 47, 49, 52], labels=False).astype(int)
        df = df.sample(frac=1, random_state=t).reset_index(drop=True)
        df.to_csv(os.path.join(out, "census", f"census_{t}.csv"), index=False)

    # CPS: employment by occupation shifts over the years; users chosen so that the footnote-31 formula gives U exactly
    os.makedirs(os.path.join(out, "cps"), exist_ok=True)
    cps_years = [1984, 1989, 1993, 1997]
    L = {y: np.exp(rng.normal(np.log(1e5), 0.6, n_occ)) * (1 + 0.15 * (y - 1984) / 13 * np.sign(off)) for y in cps_years}
    drop84 = occs[-1]                                  # no 1984 CPS workers: must be dropped
    present = {y: (np.array(occs) != drop84) if y == 1984 else np.ones(n_occ, bool) for y in cps_years}
    W = {y: L[y][present[y]].sum() for y in cps_years}   # the workforce is what the file holds
    # share path a_y rising over time; scale so that (1/4) sum users_y W84/W_y / L84 = U
    ramp = np.array([0.5, 0.8, 1.1, 1.6])
    raw_users = {y: ramp[k] * L[y] for k, y in enumerate(cps_years)}
    base_val = sum(raw_users[y] * W[1984] / W[y] for y in cps_years) / 4 / L[1984]
    scale = U / base_val
    users = {y: np.minimum(raw_users[y] * scale, L[y]) for y in cps_years}
    U_true = sum(users[y] * W[1984] / W[y] for y in cps_years) / 4 / L[1984]
    for y in cps_years:
        s = SYS[y]
        rows = []
        for i, o in enumerate(occs):
            if o == drop84 and y == 1984:
                continue
            nu, nn = 10, 10
            for j in range(nu):
                rows.append([y, users[y][i] / nu, native[s][o], 1, 1])
            for j in range(nn):
                rows.append([y, (L[y][i] - users[y][i]) / nn if L[y][i] > users[y][i] else 0.0, native[s][o], 1, 2])
            rows.append([y, 5e5, native[s][o], 2, ""])      # not employed, not in universe
            rows.append([y, 5e5, native[s][o], 1, ""])      # employed, question blank
        df = pd.DataFrame(rows, columns=["YEAR", "WEIGHT", "OCC", "EMPLOYED", "CMPWORK"])
        df.sample(frac=1, random_state=y).to_csv(os.path.join(out, "cps", f"cps_{y}.csv"), index=False)

    os.makedirs(os.path.join(out, "offshore"), exist_ok=True)
    keep = np.ones(n_occ, bool)
    keep[:4] = False                                   # four occupations lack the index: N of column 2 is smaller
    pd.DataFrame({"occ1990dd": np.array(occs)[keep], "offshore": off[keep]}).to_csv(os.path.join(out, "offshore", "offshorability.csv"), index=False)

    shutil.copytree(xfolder, os.path.join(out, "crosswalks"), dirs_exist_ok=True)
    truth = dict(occs=[int(o) for o in occs], U=list(map(float, U_true)), off=list(map(float, off)), g=list(map(float, g)),
                 H0=list(map(float, H[1980])), H2013=list(map(float, H[2013])), dropped_no_1984=int(drop84), unbalanced=int(unbalanced),
                 no_offshore=[int(o) for o in np.array(occs)[~keep]])
    json.dump(truth, open(os.path.join(out, "truth.json"), "w"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

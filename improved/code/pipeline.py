"""Steps from the person records to Table 2, columns 1 and 2, of Bessen (2016). Choices are read from settings.py."""
import io
import os
import sys
import zipfile

import numpy as np
import pandas as pd

import settings as S


class InputMissing(SystemExit):
    pass


def need(path):
    if not os.path.exists(path):
        raise InputMissing(f"STOP: input missing: {path}")
    return path


def load_crosswalk(inputs, system):
    """Dorn crosswalk native code -> occ1990dd, from the zip as distributed (.dta inside) or a CSV with columns occ, occ1990dd."""
    path = need(os.path.join(inputs, S.CROSSWALK[system]))
    if path.endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            name = [n for n in z.namelist() if n.endswith(".dta") and not n.startswith("__MACOSX")][0]
            d = pd.read_stata(io.BytesIO(z.read(name)), convert_categoricals=False)
    else:
        d = pd.read_csv(path)
    d = d[["occ", "occ1990dd"]].dropna().astype(int)
    if d["occ"].duplicated().any():
        raise SystemExit(f"STOP: crosswalk {path} maps one code to two occupations")
    m = dict(zip(d["occ"], d["occ1990dd"]))
    if S.EXTRA_COMBINE_FILE:
        extra = pd.read_csv(need(os.path.join(inputs, S.EXTRA_COMBINE_FILE)))
        comb = dict(zip(extra["occ1990dd"], extra["panel_occ"]))
        m = {k: comb.get(v, v) for k, v in m.items()}
    return m


def map_occ(codes, xw, label, log):
    out = codes.map(xw)
    miss = out.isna()
    if miss.any():
        log.append(f"{label}: {int(miss.sum())} records with a code not in the crosswalk, dropped; codes {sorted(codes[miss].unique())[:10]}")
    return out


def census_sample(df, year):
    """Page 17: ages 16 to 64, wage and salary, not unpaid family, not in institutions, 50 states."""
    keep = df["AGE"].between(S.AGE_MIN, S.AGE_MAX)
    keep &= df["CLASSWKR"] == S.WAGE_SALARY_CLASSWKR
    keep &= df["CLASSWKRD"] != S.UNPAID_FAMILY_CLASSWKRD
    keep &= ~df["GQ"].isin(S.INSTITUTIONAL_GQ)
    if not S.INCLUDE_DC:
        keep &= df["STATEFIP"] != S.DC_STATEFIP
    return df[keep].copy()


def weeks_by_interval(df2000):
    """Footnote 28: mean weeks worked in each interval category, from the 2000 sample (weighted)."""
    out = {}
    for code, (lo, hi) in S.WEEKS_INTERVALS.items():
        sub = df2000[df2000["WKSWORK1"].between(lo, hi)]
        if len(sub) == 0:
            raise SystemExit(f"STOP: no 2000 records in weeks interval {code}")
        out[code] = float(np.average(sub["WKSWORK1"], weights=sub["PERWT"]))
    return out


def occupation_hours(df, year, xw, weeks_map, log):
    df = df.copy()
    if year == 2013:
        df["weeks"] = df["WKSWORK2"].map(weeks_map)
    else:
        df["weeks"] = df["WKSWORK1"]
    df = df[(df["weeks"].fillna(0) > 0) & (df["UHRSWORK"].fillna(0) > 0)]
    df["occ"] = map_occ(df["OCC"], xw, f"census {year}", log)
    df = df.dropna(subset=["occ"])
    df = df[df["occ"] < S.MILITARY_OR_NONE_MIN]
    df["hours"] = df["PERWT"] * df["UHRSWORK"] * df["weeks"]
    return df.groupby("occ")["hours"].sum()


def growth(h0, h1, years):
    if S.GROWTH == "log":
        return 100 * np.log(h1 / h0) / years
    if S.GROWTH == "compound":
        return 100 * ((h1 / h0) ** (1 / years) - 1)
    raise SystemExit(f"STOP: unknown GROWTH {S.GROWTH}")


def computer_use(cps, log):
    """Footnote 31. cps: dict year -> (DataFrame, crosswalk). Returns Series U by occupation."""
    users, emp = {}, {}
    for y, (df, xw) in cps.items():
        df = df[(df["EMPLOYED"] == 1) & df["CMPWORK"].isin([1, 2])].copy()
        df["occ"] = map_occ(df["OCC"], xw, f"cps {y}", log)
        df = df.dropna(subset=["occ"])
        df = df[df["occ"] < S.MILITARY_OR_NONE_MIN]
        emp[y] = df.groupby("occ")["WEIGHT"].sum()
        users[y] = df[df["CMPWORK"] == 1].groupby("occ")["WEIGHT"].sum()
    base = S.BASE_CPS_YEAR
    W = {y: emp[y].sum() for y in emp}
    if S.COMPUTER_USE == "rebased":
        num = sum(users[y].reindex(emp[base].index, fill_value=0) * (W[base] / W[y]) for y in S.CPS_YEARS)
        U = num / len(S.CPS_YEARS) / emp[base]
    elif S.COMPUTER_USE == "simple":
        shares = pd.concat([(users[y].reindex(emp[y].index, fill_value=0) / emp[y]).rename(y) for y in S.CPS_YEARS], axis=1)
        U = shares.mean(axis=1)
    else:
        raise SystemExit(f"STOP: unknown COMPUTER_USE {S.COMPUTER_USE}")
    return U.rename("U")


def wls(y, X, w):
    """Weighted least squares with a constant; returns coefficients and ordinary WLS standard errors."""
    X = np.column_stack([np.ones(len(y)), X])
    W = w / w.mean()
    XtWX = X.T @ (X * W[:, None])
    b = np.linalg.solve(XtWX, X.T @ (W * y))
    e = y - X @ b
    n, k = X.shape
    s2 = (W * e ** 2).sum() / (n - k)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(XtWX)))
    ybar = np.average(y, weights=W)
    r2 = 1 - (W * e ** 2).sum() / (W * (y - ybar) ** 2).sum()
    adj = 1 - (1 - r2) * (n - 1) / (n - k)
    return b, se, adj


def run(inputs):
    log = []
    xws = {s: load_crosswalk(inputs, s) for s in S.CROSSWALK}
    raw = {y: pd.read_csv(need(os.path.join(inputs, S.CENSUS_FILE.format(year=y)))) for y in S.YEARS}
    samp = {y: census_sample(raw[y], y) for y in S.YEARS}
    for y in S.YEARS:
        log.append(f"census {y}: {len(raw[y])} records read, {len(samp[y])} in the sample")
    wmap = weeks_by_interval(samp[S.WEEKS_2013_FROM_YEAR][lambda d: d["WKSWORK1"].fillna(0) > 0])
    hours = pd.concat({y: occupation_hours(samp[y], y, xws[S.CODE_SYSTEM[y]], wmap, log) for y in S.YEARS}, axis=1)
    n_all = len(hours)
    if S.BALANCED_ALL_YEARS:
        hours = hours[(hours.fillna(0) > 0).all(axis=1)]
    log.append(f"panel: {n_all} occupations seen, {len(hours)} in all years, {n_all - len(hours)} dropped")
    T = S.GROWTH_END - S.GROWTH_START
    g = growth(hours[S.GROWTH_START], hours[S.GROWTH_END], T).rename("growth")
    wt = {"start": hours[S.GROWTH_START], "end": hours[S.GROWTH_END],
          "mean": (hours[S.GROWTH_START] + hours[S.GROWTH_END]) / 2}[S.WEIGHT].rename("weight")

    cps = {}
    for y in S.CPS_YEARS:
        cps[y] = (pd.read_csv(need(os.path.join(inputs, S.CPS_FILE.format(year=y)))), xws[S.CODE_SYSTEM[y]])
    U = computer_use(cps, log)
    off = pd.read_csv(need(os.path.join(inputs, S.OFFSHORE_FILE)))
    off = off.drop_duplicates("occ1990dd").set_index("occ1990dd")["offshore"]

    d = pd.concat([g, wt, U, off.rename("offshore")], axis=1, join="outer").loc[hours.index]
    nodata = d["U"].isna().sum()
    log.append(f"computer use missing (no 1984 CPS workers) for {nodata} panel occupations, dropped")
    res = {}
    for col, xs in ((1, ["U"]), (2, ["U", "offshore"])):
        dd = d.dropna(subset=["growth", "weight"] + xs)
        b, se, adj = wls(dd["growth"].values, dd[xs].values, dd["weight"].values)
        mean_u = np.average(dd["U"], weights=dd["weight"]) if S.MEAN_WEIGHTED else dd["U"].mean()
        res[col] = dict(coef_U=b[1], se_U=se[1], coef_off=(b[2] if len(xs) > 1 else np.nan), se_off=(se[2] if len(xs) > 1 else np.nan),
                        adj_r2=adj, N=len(dd), mean_U=mean_u, contribution=b[1] * mean_u, se_contribution=se[1] * mean_u)
    mean_growth = np.average(d["growth"], weights=d["weight"])
    return res, dict(mean_growth=mean_growth, panel_n=len(hours), hours=hours, data=d, log=log, weeks_map=wmap)

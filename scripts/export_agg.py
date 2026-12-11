import pandas as pd, numpy as np, json
import statsmodels.formula.api as smf
from scipy import stats
OUT = "/home/user/work/portfolio_data/"
raw = pd.read_csv("data/raw_rent.csv", dtype=str)
num = lambda s: pd.to_numeric(s.str.replace(",", "").str.strip(), errors="coerce")
df = pd.DataFrame({"gu": raw.gu, "apt": raw.aptNm.str.strip(), "area": num(raw.excluUseAr),
    "deposit": num(raw.deposit), "rent": num(raw.monthlyRent), "pre_deposit": num(raw.preDeposit),
    "pre_rent": num(raw.preMonthlyRent), "ctype": raw.contractType.str.strip(), "by": num(raw.buildYear)})
df["ym"] = pd.to_datetime(dict(year=num(raw.dealYear), month=num(raw.dealMonth), day=1)).dt.to_period("M")
df.loc[df.pre_deposit.notna() & df.pre_rent.isna(), "pre_rent"] = 0
df["wolse"] = df.rent > 0
df["size"] = pd.cut(df.area, [0, 60, 85, 1e9], labels=["60㎡ 이하", "60~85㎡", "85㎡ 초과"])
df["jp"] = np.where(~df.wolse, df.deposit / df.area, np.nan)
d = df[df.ym <= pd.Period("2026-10", "M")].copy(); d["year"] = d.ym.dt.year
d["key"] = d.gu + "|" + d.apt + "|" + d.by.astype("Int64").astype(str)
ak = d.groupby("key").wolse.agg(["size", "mean"])
d["ro"] = d.key.isin(ak[(ak["size"] >= 50) & (ak["mean"] >= .95)].index)

m = d.groupby("ym").agg(contracts=("wolse", "size"), share=("wolse", "mean")).reset_index()
m["share_excl"] = d[~d.ro].groupby("ym").wolse.mean().values
m["t"] = np.arange(len(m)); m["share_pct"] = m.share * 100
m["post1"] = (m.ym >= pd.Period("2025-07", "M")).astype(int); m["post2"] = (m.ym >= pd.Period("2025-11", "M")).astype(int)
m["t1"] = (m.t - m[m.post1 == 1].t.min()).clip(lower=0) * m.post1; m["t2"] = (m.t - m[m.post2 == 1].t.min()).clip(lower=0) * m.post2
its = smf.ols("share_pct ~ t + post1 + t1 + post2 + t2", m).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
h1 = smf.ols("share ~ t", m).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
m["its_fit"] = its.fittedvalues / 100
m["pre_trend"] = (its.params.Intercept + its.params.t * m.t) / 100
mo = m[["ym", "contracts", "share", "share_excl", "its_fit", "pre_trend"]].copy(); mo["month"] = mo.ym.astype(str) + "-01"
mo.drop(columns="ym")[["month", "contracts", "share", "share_excl", "its_fit", "pre_trend"]].round(4).to_csv(OUT + "monthly.csv", index=False)

y = d.groupby("year").agg(contracts=("wolse", "size"), share=("wolse", "mean"))
y["share_excl"] = d[~d.ro].groupby("year").wolse.mean()
y.round(4).reset_index().to_csv(OUT + "yearly.csv", index=False)

def gu_tab(x):
    a, b = x[x.year == 2023], x[x.year == 2026]
    g = pd.DataFrame({"share_2023": a.groupby("gu").wolse.mean(), "share_2026": b.groupby("gu").wolse.mean(),
        "jeonse_growth_pct": (b.groupby("gu").jp.median() / a.groupby("gu").jp.median() - 1) * 100, "contracts_2026": b.groupby("gu").size()})
    g["share_change_pp"] = (g.share_2026 - g.share_2023) * 100
    return g
g = gu_tab(d); gx = gu_tab(d[~d.ro])
g["share_change_pp_excl"] = gx.share_change_pp
g.round(4).reset_index().to_csv(OUT + "gu.csv", index=False)
r_all = stats.pearsonr(g.jeonse_growth_pct, g.share_change_pp); r_ex = stats.pearsonr(gx.jeonse_growth_pct, gx.share_change_pp)

rn = d[(d.ctype == "갱신") & d.pre_deposit.notna() & (d.pre_rent == 0)].copy()
rn["quarter"] = rn.ym.dt.asfreq("Q").astype(str)
q = rn.groupby("quarter").agg(renewals=("wolse", "size"), conversion=("wolse", "mean")).reset_index()
q["partial"] = q.quarter.eq("2026Q4")
q.round(4).to_csv(OUT + "renewal_quarterly.csv", index=False)
late = rn.ym >= pd.Period("2025-07", "M")
chi2, pchi, *_ = stats.chi2_contingency(pd.crosstab(late, rn.wolse))

sz = d.groupby([d.ym.dt.asfreq("Q").astype(str).rename("quarter"), "size"], observed=True).wolse.mean().rename("share").reset_index()
sz.round(4).to_csv(OUT + "size_quarterly.csv", index=False)

st = {
 "share_2023": y.share[2023], "share_2026": y.share[2026], "share_excl_2023": y.share_excl[2023], "share_excl_2026": y.share_excl[2026],
 "trend_pp_per_year": h1.params.t * 1200, "trend_p": h1.pvalues.t,
 "r_gu": r_all[0], "r_gu_p": r_all[1], "r_gu_excl": r_ex[0], "r_gu_excl_p": r_ex[1],
 "conv_before": rn[~late].wolse.mean(), "conv_after": rn[late].wolse.mean(), "conv_chi2_p": pchi,
 "conv_peak": q.conversion.max(),
 "its_level_627": its.params.post1, "its_level_627_p": its.pvalues.post1, "its_slope_627": its.params.t1, "its_slope_627_p": its.pvalues.t1,
 "its_level_1015": its.params.post2, "its_level_1015_p": its.pvalues.post2, "its_slope_1015": its.params.t2, "its_slope_1015_p": its.pvalues.t2,
 "pre_slope_pp_month": its.params.t,
 "total_contracts": len(d), "raw_rows": len(df), "rental_only_complexes": int(d[d.ro].key.nunique()), "rental_only_share_2023": d[d.year==2023].ro.mean(), "rental_only_share_2026": d[d.year==2026].ro.mean(),
}
pd.DataFrame([st]).round(6).to_csv(OUT + "stats.csv", index=False)
print(json.dumps({k: round(float(v), 4) for k, v in st.items()}, ensure_ascii=False, indent=0))

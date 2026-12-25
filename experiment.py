"""M4 - free night delivery vs control. Unit of analysis = ASSIGNED USER (all 42,000, incl. zero-order users),
intention-to-treat. Window = since launch (28 Sep, weeks 9-16)."""
import pandas as pd, numpy as np, json
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep
rng = np.random.default_rng(42)
o = pd.read_parquet("data/clean/orders_clean.parquet")
ex = pd.read_csv("data/raw/experiment_assignment.csv"); cu = pd.read_csv("data/raw/customers.csv")
cu["city"] = cu.city.str.strip().str.title(); cu["signup_date"] = pd.to_datetime(cu.signup_date)
u = ex.merge(cu, on="customer_id"); u["treat"] = (u.experiment_group == "free_delivery").astype(int)
pre = o[~o.post_launch]; post = o[o.post_launch]
res = {}

# ---------- 1. randomisation check
bal = []
ct = pd.crosstab(u.city, u.treat); chi = stats.chi2_contingency(ct)
bal.append(("city mix (chi-square)", "", "", chi[1]))
u["signup_age_days"] = (pd.Timestamp("2026-09-28") - u.signup_date).dt.days
p = pre.groupby("customer_id").agg(pre_orders=("gmv", "size"), pre_gmv=("gmv", "sum"))
u = u.merge(p, on="customer_id", how="left").fillna({"pre_orders": 0, "pre_gmv": 0})
for c, lab in [("signup_age_days", "account age at launch (days)"), ("pre_orders", "pre-launch orders / user (8 wks)"), ("pre_gmv", "pre-launch GMV / user")]:
    a, b = u[u.treat == 1][c], u[u.treat == 0][c]
    smd = (a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2)
    bal.append((lab, round(a.mean(), 3), round(b.mean(), 3), stats.ttest_ind(a, b, equal_var=False).pvalue, round(smd, 4)))
bal = pd.DataFrame([(r[0], r[1], r[2], r[3], r[4] if len(r) > 4 else np.nan) for r in bal],
                   columns=["check", "free_delivery", "control", "p_value", "std_mean_diff"])
# pre-launch order-share by group as a pre-period A/A test
print("RANDOMISATION\n", bal.to_string(index=False), "\nsizes", u["treat"].value_counts().to_dict())
print("city x group\n", pd.crosstab(u.city, u.experiment_group, normalize="columns").round(4))
bal.to_csv("reports/exp_balance.csv", index=False)

# ---------- 2. outcomes per assigned user
nt = post[post.is_night]; dy = post[~post.is_night]
def per_user(df, name, col=None):
    s = (df.groupby("customer_id")[col].sum() if col else df.groupby("customer_id").size()).rename(name)
    return u.set_index("customer_id")[["treat"]].join(s).fillna({name: 0})
U = u.set_index("customer_id")[["treat"]]
U["night_orders"] = nt.groupby("customer_id").size(); U["night_gmv"] = nt.groupby("customer_id").gmv.sum()
U["night_margin_pre_store"] = nt.groupby("customer_id").margin_pre_store.sum()
U["night_refund"] = nt.groupby("customer_id").refunded_gmv.sum()
U["day_orders"] = dy.groupby("customer_id").size(); U["day_margin"] = dy.groupby("customer_id").margin_pre_store.sum()
U = U.fillna(0); U["converted"] = (U.night_orders > 0).astype(int)
U["total_margin_pre_store"] = U.night_margin_pre_store + U.day_margin

def diff(col, label, boot=True):
    a, b = U[U["treat"] == 1][col].values, U[U["treat"] == 0][col].values
    d = a.mean() - b.mean(); t = stats.ttest_ind(a, b, equal_var=False)
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    ci = (d - 1.96 * se, d + 1.96 * se)
    return dict(metric=label, free=a.mean(), control=b.mean(), diff=d, rel_lift_pct=100 * d / b.mean(), ci_lo=ci[0], ci_hi=ci[1], p=t.pvalue)
rows = []
# conversion: two-proportion z test + Newcombe-style CI
a, b = U[U["treat"] == 1].converted, U[U["treat"] == 0].converted
z, pz = proportions_ztest([a.sum(), b.sum()], [len(a), len(b)])
lo, hi = confint_proportions_2indep(a.sum(), len(a), b.sum(), len(b), method="wald")
rows.append(dict(metric="Night conversion (% users with >=1 night order)", free=100 * a.mean(), control=100 * b.mean(), diff=100 * (a.mean() - b.mean()),
                 rel_lift_pct=100 * (a.mean() / b.mean() - 1), ci_lo=100 * lo, ci_hi=100 * hi, p=pz))
rows.append(diff("night_orders", "Night orders per assigned user (frequency)"))
# frequency among converters, AOV (order-level, clustered by user -> bootstrap by user)
conv = U[U.converted == 1]; fa, fb = conv[conv["treat"] == 1].night_orders.values, conv[conv["treat"] == 0].night_orders.values
t = stats.ttest_ind(fa, fb, equal_var=False); d = fa.mean() - fb.mean(); se = np.sqrt(fa.var(ddof=1) / len(fa) + fb.var(ddof=1) / len(fb))
rows.append(dict(metric="Night orders per ordering user", free=fa.mean(), control=fb.mean(), diff=d, rel_lift_pct=100 * d / fb.mean(), ci_lo=d - 1.96 * se, ci_hi=d + 1.96 * se, p=t.pvalue))
ng = nt.merge(U[["treat"]], left_on="customer_id", right_index=True)
def boot_ratio(df, num, den, B=2000):
    """cluster bootstrap over users: ratio-of-sums metric by group (per order)."""
    g = df.groupby(["customer_id", "treat"]).agg(n=(den, "size"), s=(num, "sum")).reset_index()
    gt, gc = g[g["treat"] == 1], g[g["treat"] == 0]
    est = lambda x: x.s.sum() / x.n.sum()
    diffs = []
    for _ in range(B):
        i, j = rng.integers(0, len(gt), len(gt)), rng.integers(0, len(gc), len(gc))
        diffs.append(est(gt.iloc[i]) - est(gc.iloc[j]))
    d = est(gt) - est(gc); lo, hi = np.percentile(diffs, [2.5, 97.5])
    p = 2 * min((np.array(diffs) <= 0).mean(), (np.array(diffs) >= 0).mean())
    return est(gt), est(gc), d, lo, hi, max(p, 1 / B)
for col, lab in [("gmv", "Night AOV (GMV per order)"), ("margin_pre_store", "Night margin per order before store cost (Rs)"), ("net_revenue", "Night net revenue per order (Rs)")]:
    f, c, d, lo, hi, p = boot_ratio(ng, col, "gmv")
    rows.append(dict(metric=lab, free=f, control=c, diff=d, rel_lift_pct=100 * d / c, ci_lo=lo, ci_hi=hi, p=p))
rows.append(diff("night_margin_pre_store", "Night margin per ASSIGNED user before store cost (Rs)"))
rows.append(diff("day_orders", "GUARDRAIL: day orders per assigned user"))
rows.append(diff("total_margin_pre_store", "Total margin per assigned user (night+day) before store cost (Rs)"))
R = pd.DataFrame(rows); R.to_csv("reports/exp_results.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.float_format", lambda x: f"{x:,.4f}")
print("\nRESULTS\n", R.to_string(index=False))

# ---------- 3. incremental economics of the free-delivery treatment
n_free, n_ctrl = (U["treat"] == 1).sum(), (U["treat"] == 0).sum()
inc_orders = U[U["treat"] == 1].night_orders.sum() - U[U["treat"] == 0].night_orders.sum() * n_free / n_ctrl
inc_margin = U[U["treat"] == 1].night_margin_pre_store.sum() - U[U["treat"] == 0].night_margin_pre_store.sum() * n_free / n_ctrl
print(f"\nfree-delivery arm: observed night orders {int(U[U['treat']==1].night_orders.sum()):,}; incremental vs control-scaled {inc_orders:,.0f}; incremental pre-store margin Rs {inc_margin:,.0f}")
print("fee waiver cost = Rs25 x free-arm night orders =", f"Rs {25*U[U['treat']==1].night_orders.sum():,.0f}")

# ---------- 4. novelty / week by week
wk = post.copy(); wk = wk[wk.is_night].merge(U[["treat"]], left_on="customer_id", right_index=True)
W = []
for w in range(9, 17):
    s = wk[wk.week == w]; na = s[s["treat"] == 1].customer_id.nunique(); nb = s[s["treat"] == 0].customer_id.nunique()
    oa, ob = (s["treat"] == 1).sum() / n_free, (s["treat"] == 0).sum() / n_ctrl
    # bootstrap CI on lift via user-level weekly counts
    ua = U[U["treat"] == 1].index.to_series().map(s[s["treat"] == 1].groupby("customer_id").size()).fillna(0).values
    ub = U[U["treat"] == 0].index.to_series().map(s[s["treat"] == 0].groupby("customer_id").size()).fillna(0).values
    d = ua.mean() - ub.mean(); se = np.sqrt(ua.var(ddof=1) / len(ua) + ub.var(ddof=1) / len(ub))
    W.append(dict(week=w, free_orders_per_user=oa, control_orders_per_user=ob, diff=d, lift_pct=100 * d / ob,
                  lift_lo_pct=100 * (d - 1.96 * se) / ob, lift_hi_pct=100 * (d + 1.96 * se) / ob, p=stats.ttest_ind(ua, ub, equal_var=False).pvalue,
                  free_conv_pct=100 * na / n_free, control_conv_pct=100 * nb / n_ctrl))
W = pd.DataFrame(W); W.to_csv("reports/exp_weekly.csv", index=False); print("\nWEEKLY\n", W.round(4).to_string(index=False))
sl = stats.linregress(W.week, W.lift_pct); print(f"\nlift trend: {sl.slope:+.2f} pct-pts/week (p={sl.pvalue:.3f}); first-2-wk lift {W.lift_pct[:2].mean():.1f}% vs last-2-wk {W.lift_pct[-2:].mean():.1f}%")
# user-level interaction test: orders ~ T * week
import statsmodels.formula.api as smf
long = wk.groupby(["customer_id", "week"]).size().rename("n").reset_index()
grid = pd.MultiIndex.from_product([U.index, range(9, 17)], names=["customer_id", "week"]).to_frame(index=False).merge(long, how="left").fillna({"n": 0}).merge(U[["treat"]], left_on="customer_id", right_index=True)
grid["wk"] = grid.week - 9
m = smf.ols("n ~ treat*wk", grid).fit(cov_type="cluster", cov_kwds={"groups": grid.customer_id.astype("category").cat.codes})
print(m.summary().tables[1])
# ---------- 5. who responds? by city
C = []
for city, s in U.join(u.set_index("customer_id").city).groupby("city"):
    a, b = s[s["treat"] == 1].night_orders, s[s["treat"] == 0].night_orders
    C.append((city, a.mean(), b.mean(), 100 * (a.mean() / b.mean() - 1), stats.ttest_ind(a, b, equal_var=False).pvalue))
print("\nBY CITY\n", pd.DataFrame(C, columns=["city", "free", "control", "lift_pct", "p"]).to_string(index=False))

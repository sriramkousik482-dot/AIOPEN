"""Bonus 1: do night users also order more during the day?  Bonus 2: 4-week night demand forecast."""
import pandas as pd, numpy as np
from scipy import stats
import statsmodels.api as sm
o = pd.read_parquet("data/clean/orders_clean.parquet")
users = pd.read_csv("data/raw/experiment_assignment.csv")[["customer_id", "experiment_group"]]
night_users = set(o[o.post_launch & o.is_night].customer_id)
day = o[~o.is_night]
pre_w, post_w = 8, 8
u = users.copy(); u["night_user"] = u.customer_id.isin(night_users)
u["day_pre_pw"] = u.customer_id.map(day[~day.post_launch].groupby("customer_id").size()).fillna(0) / pre_w
u["day_post_pw"] = u.customer_id.map(day[day.post_launch].groupby("customer_id").size()).fillna(0) / post_w
u["change"] = u.day_post_pw - u.day_pre_pw
t = u.groupby("night_user")[["day_pre_pw", "day_post_pw", "change"]].mean()
print(t.round(4)); print("share night users", u.night_user.mean().round(3))
a, b = u[u.night_user].change, u[~u.night_user].change
dd = a.mean() - b.mean(); se = np.sqrt(a.var() / len(a) + b.var() / len(b))
print(f"diff-in-diff (night users vs others): {dd:+.4f} day orders/user/week, 95% CI [{dd-1.96*se:+.4f},{dd+1.96*se:+.4f}], p={stats.ttest_ind(a,b,equal_var=False).pvalue:.3f}")
print("level: night users order", round(u[u.night_user].day_post_pw.mean() / u[~u.night_user].day_post_pw.mean(), 2), "x as many day orders as non-night users (post)  |  pre-launch ratio:", round(u[u.night_user].day_pre_pw.mean() / u[~u.night_user].day_pre_pw.mean(), 2))
# experiment: free vs control effect on day orders (causal, ITT) was in exp_results (+0.95%, n.s.)
h = pd.DataFrame({"night_user": ["no", "yes"], "day_orders_pw_pre": t.day_pre_pw.values, "day_orders_pw_post": t.day_post_pw.values}); h.to_csv("reports/bonus_day_halo.csv", index=False)

# ---- forecast: weekly night orders, weeks 17-20. Two scenarios from the control arm (fee kept) and the observed mix.
nt = o[o.post_launch & o.is_night]
wk = nt.groupby("week").size()
ctl = nt[nt.experiment_group == "control"].groupby("week").size() * 42000 / 20902      # "fee restored for everyone" demand
rows = []
for name, s in [("as-is (free delivery half of users)", wk), ("fee restored for all (control-arm run-rate)", ctl)]:
    y = s.loc[11:16]; X = sm.add_constant(np.arange(len(y))); m = sm.OLS(y.values, X).fit()
    fx = sm.add_constant(np.arange(len(y), len(y) + 4)); pr = m.get_prediction(fx).summary_frame(alpha=0.2)
    for i, w in enumerate(range(17, 21)):
        rows.append(dict(scenario=name, week=w, forecast=pr["mean"].iloc[i], lo80=pr["obs_ci_lower"].iloc[i], hi80=pr["obs_ci_upper"].iloc[i]))
F = pd.DataFrame(rows); F.to_csv("reports/bonus_forecast.csv", index=False); print(F.round(0).to_string(index=False))
print("weekly actuals", wk.to_dict()); print("control scaled", ctl.round(0).to_dict())

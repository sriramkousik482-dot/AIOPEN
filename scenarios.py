"""Decision support: store-night break-even and 'what if' scenarios (night, since launch)."""
import pandas as pd, numpy as np
o = pd.read_parquet("data/clean/orders_clean.parquet"); st = pd.read_parquet("data/clean/stores.parquet")
o = o[o.post_launch & o.is_night]; N = 56; POOL = 2300 * N
scale = 42000 / 20902                      # control arm scaled to the full user base
rows = []
for city, s in o.groupby("city"):
    k = int(st[(st.city == city) & st.night_enabled].shape[0]); pool = k * POOL
    actual = (s.margin_pre_store.sum() - pool)
    c = s[s.experiment_group == "control"]
    ctl_orders, ctl_pre = len(c) * scale, c.margin_pre_store.sum() * scale       # everyone pays the fee, everyone behaves like control
    rows.append(dict(city=city, stores=k, orders=len(s), orders_per_store_night=len(s) / (k * N),
        pre_store_margin_per_order=s.margin_pre_store.mean(), breakeven_orders_per_store_night=2300 / s.margin_pre_store.mean(),
        actual_night_profit=actual,
        scenario_fee_kept_profit=ctl_pre - pool, scen_orders_per_store_night=ctl_orders / (k * N),
        scen_breakeven=2300 / c.margin_pre_store.mean()))
D = pd.DataFrame(rows); D.loc[len(D)] = ["TOTAL", D.stores.sum(), D.orders.sum(), D.orders.sum() / (D.stores.sum() * N), o.margin_pre_store.mean(), 2300 / o.margin_pre_store.mean(),
    D.actual_night_profit.sum(), D.scenario_fee_kept_profit.sum(), np.nan, np.nan]
pd.set_option("display.width", 250); print(D.round(1).to_string(index=False)); D.to_csv("reports/scenarios_by_city.csv", index=False)
sp = o.groupby(["city", "store_id"]).size().div(N).rename("orders_per_night").reset_index()
sp["margin_per_night"] = o.groupby("store_id").margin_pre_store.sum().div(N).reindex(sp.store_id).values - 2300
print(sp.sort_values("margin_per_night").round(1).to_string(index=False)); sp.to_csv("reports/store_night_economics.csv", index=False)
# weekly store-night volume (last 4 weeks) -> run-rate
w = o[o.week >= 13]; print("last-4-week night orders/store-night:", round(len(w) / (16 * 28), 1), " pre-store margin/order", round(w.margin_pre_store.mean(), 2))
# fee-restored AND free-arm lift fully faded: use control run-rate last 4 weeks
c = w[w.experiment_group == "control"]; print("control last-4-wk orders/store-night (scaled):", round(len(c) * scale / (16 * 28), 1))

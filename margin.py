"""M2 - contribution margin build-up by hour band and city (since launch, delivered, cleaned).
Waterfall per order: GMV -> less discount -> (22% goods margin) + delivery fee = net revenue
 -> less rider (by IST hour) -> less packaging -> less night store cost = contribution margin.
Night store cost = n_night_enabled_stores x 56 nights x Rs2300 (every store-night, incl. empty ones),
allocated PER CITY to that city's night orders (each city carries only its own stores' cost)."""
import pandas as pd
o = pd.read_parquet("data/clean/orders_clean.parquet"); st = pd.read_parquet("data/clean/stores.parquet")
o = o[o.post_launch].copy()
nights = o.date.nunique()
pool = st[st.night_enabled].groupby("city").size().mul(nights * 2300.0).rename("night_store_pool")
o["disc_loss"] = o.discount
g = o.groupby(["city", "hour_band"]).agg(orders=("gmv", "size"), gmv=("gmv", "sum"), discount=("discount", "sum"),
    net_revenue=("net_revenue", "sum"), rider=("rider_cost", "sum"), packaging=("packaging_cost", "sum"),
    refunded_gmv=("refunded_gmv", "sum")).reset_index()
g = g.merge(pool, left_on="city", right_index=True)
g["store_cost"] = g.night_store_pool.where(g.hour_band.str.startswith("Night"), 0.0)
g["margin_total"] = g.net_revenue - g.rider - g.packaging - g.store_cost
for c in ["gmv", "discount", "net_revenue", "rider", "packaging", "store_cost", "margin_total"]:
    g[c + "_per_order"] = (g[c] / g.orders).round(2)
# sensitivity: refunds also hit margin (refunded GMV is returned cash; conservative)
g["margin_per_order_after_refunds"] = ((g.margin_total - g.refunded_gmv) / g.orders).round(2)
g.drop(columns=["night_store_pool"]).to_csv("reports/margin_by_band_city.csv", index=False)
b = g.groupby("hour_band")[["orders", "gmv", "discount", "net_revenue", "rider", "packaging", "store_cost", "margin_total", "refunded_gmv"]].sum()
for c in ["gmv", "discount", "net_revenue", "rider", "packaging", "store_cost", "margin_total"]:
    b[c + "_po"] = (b[c] / b.orders).round(2)
b["margin_after_refunds_po"] = ((b.margin_total - b.refunded_gmv) / b.orders).round(2)
b.to_csv("reports/margin_by_band.csv")
pd.set_option("display.width", 250)
print(b[["orders", "gmv_po", "discount_po", "net_revenue_po", "rider_po", "packaging_po", "store_cost_po", "margin_total_po", "margin_after_refunds_po"]])
print(g[["city", "hour_band", "orders", "net_revenue_per_order", "rider_per_order", "store_cost_per_order", "margin_total_per_order", "margin_per_order_after_refunds"]].to_string(index=False))
# store-night utilisation: how many orders per store-night?
sn = o[o.is_night].groupby(["store_id", "date"]).size()
tot_sn = int(st.night_enabled.sum()) * nights
print("\nstore-nights", tot_sn, "with orders", len(sn), "avg orders/store-night", round(len(o[o.is_night]) / tot_sn, 1), "empty store-nights", tot_sn - len(sn))
need = 2300 / (o[o.is_night].net_revenue.mean() - 58 - 7)
print("break-even orders per store-night at current unit economics:", round(need, 1))
# margin if fee kept (control-like pricing)
n = o[o.is_night]; print(n.groupby("experiment_group")[["delivery_fee", "net_revenue"]].mean())

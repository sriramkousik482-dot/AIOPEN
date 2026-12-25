"""M1 - Data cleaning. Reads data/raw, writes data/clean/*.parquet and reports/dq_log.csv

Every step records (issue, rows_before, rows_after, rows_affected, fix)."""
import pandas as pd, numpy as np, json
from pathlib import Path

RAW, OUT = Path("data/raw"), Path("data/clean")
LAUNCH = pd.Timestamp("2026-09-28")          # IST, week 9
START = pd.Timestamp("2026-08-03")           # IST, week 1 (Monday)
CITY_MAP = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
            "mumbai": "Mumbai", "bombay": "Mumbai",
            "gurugram": "Gurugram", "gurgaon": "Gurugram",
            "hyderabad": "Hyderabad", "hyd": "Hyderabad"}
log = []
def rec(issue, before, after, fix):
    log.append(dict(issue=issue, rows_before=before, rows_after=after,
                    rows_affected=before - after if before != after else None, fix=fix))

o = pd.read_csv(RAW / "orders.csv")
n0 = len(o)

# ---- 1. timestamps: legacy_pos = UTC ("...Z"), app = IST -> everything to IST
is_utc = o.created_at.str.endswith("Z")
assert (is_utc == (o.source_system == "legacy_pos")).all()
ts = pd.to_datetime(o.created_at.str.replace("T", " ").str.replace("Z", "", regex=False))
o["ts_ist"] = ts.where(~is_utc, ts + pd.Timedelta(hours=5, minutes=30))
night_raw_wrong = ((ts.dt.hour < 4) != (o.ts_ist.dt.hour < 4)).sum()
log.append(dict(issue="Mixed UTC / IST timestamps", rows_before=int(is_utc.sum()), rows_after=0,
    rows_affected=int(is_utc.sum()),
    fix=f"All legacy_pos rows ('Z' suffix) are UTC; +5:30 applied. Reading the raw stamp as IST would misclassify night/day for {int(night_raw_wrong):,} rows."))

# ---- 2. city spellings
raw_spell = o.city.nunique()
o["city"] = o.city.str.strip().str.lower().map(CITY_MAP)
assert o.city.notna().all()
changed = (pd.read_csv(RAW / "orders.csv").city != o.city).sum()
log.append(dict(issue="City spelling variants", rows_before=raw_spell, rows_after=o.city.nunique(),
    rows_affected=int(changed), fix="trim + lowercase + map (Bangalore/BLR/bengaluru->Bengaluru, Bombay->Mumbai, Gurgaon->Gurugram, Hyd->Hyderabad); 13 spellings -> 4 cities"))

# ---- 3. test orders
t = o.is_test
assert (t == o.order_id.str.startswith("T")).all() and (t == (o.customer_id == "C_TEST_QA")).all()
test_rows = int(t.sum()); test_ids = set(o.loc[t, "order_id"])

# ---- 4. duplicates (on order_id, AFTER tz normalisation so the IST/UTC copies agree)
o["is_refund"] = o.status == "REFUNDED"
key_cols = ["order_id", "customer_id", "store_id", "gmv", "status", "ts_ist"]
dups_order = int(o[~o.is_refund].order_id.duplicated().sum())
dups_ref = int(o[o.is_refund].order_id.duplicated().sum())
exact_raw = int(pd.read_csv(RAW / "orders.csv").duplicated().sum())
assert not o.duplicated("order_id").sum() - dups_order - dups_ref
assert o.duplicated(key_cols).sum() == o.duplicated("order_id").sum()   # every dup is a true copy
b = len(o); o = o.sort_values(["order_id", "source_system"]).drop_duplicates("order_id", keep="first")
log.append(dict(issue="Duplicate order rows", rows_before=b, rows_after=len(o), rows_affected=b - len(o),
    fix=f"drop_duplicates(order_id). {dups_order:,} order dups + {dups_ref:,} refund-row dups. Only {exact_raw:,} are exact raw-row copies; the rest are the same order logged by both systems with timestamps differing by 5:30 until converted. Copies identical on all keys -> keeping first is safe."))

# ---- 5. test orders removed
b = len(o); o = o[~o.is_test]
log.append(dict(issue="Test orders (is_test / C_TEST_QA / T-prefix)", rows_before=b, rows_after=len(o), rows_affected=b - len(o),
    fix=f"removed; {test_rows} raw test rows, of which {len(test_ids & set(o.order_id))} remain after de-dup (should be 0)"))

# ---- 6. refunds: negative rows linked to original order via order_id minus '-R'
ref = o[o.is_refund].copy()
ref["base_id"] = ref.order_id.str.replace("-R", "", regex=False)
orig = o[~o.is_refund].copy()
assert ref.base_id.isin(orig.order_id).all()
assert ref.base_id.is_unique
refunds = ref.set_index("base_id").gmv.mul(-1).rename("refunded_gmv")
gap = (ref.set_index("base_id").ts_ist - orig.set_index("order_id").ts_ist.reindex(ref.base_id).values)
log.append(dict(issue="Refunds stored as negative rows (status REFUNDED, id suffix -R)", rows_before=len(ref), rows_after=0,
    rows_affected=len(ref), fix=f"split out, sign flipped, joined to original order on order_id. Refund timestamp is always original +6 hours (so a night order's refund would land in the day band if joined on time) -> refunds attributed to the ORIGINAL order's band. Total refunded GMV Rs {refunds.sum():,.0f}"))
o = orig.merge(refunds, left_on="order_id", right_index=True, how="left")
o["refunded_gmv"] = o.refunded_gmv.fillna(0.0)

# ---- 7. cancelled
b = len(o); cancelled = int((o.status == "CANCELLED").sum()); o = o[o.status == "DELIVERED"]
log.append(dict(issue="Cancelled orders (no delivery)", rows_before=b, rows_after=len(o), rows_affected=cancelled,
    fix="excluded; analysis is on delivered orders only (per questions.md)"))

# ---- 8. store/city consistency
st = pd.read_csv(RAW / "stores.csv"); st["city"] = st.city.str.strip()
o = o.merge(st.rename(columns={"city": "store_city"}), on="store_id", how="left")
mism = int((o.city != o.store_city).sum())
log.append(dict(issue="Order city vs store city mismatch", rows_before=mism, rows_after=mism, rows_affected=0, fix="checked, none found" if mism == 0 else "FLAG"))

# ---- derived fields
cost = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
cs = json.load(open(RAW / "cost_sheet.json"))
o["date"] = o.ts_ist.dt.normalize(); o["hour"] = o.ts_ist.dt.hour
o["hour_band"] = pd.cut(o.hour, [-1, 3, 10, 16, 23], labels=["Night (0-4)", "Morning (4-11)", "Afternoon (11-17)", "Evening (17-24)"]).astype(str)
o["is_night"] = o.hour < 4
o["week"] = ((o.date - START).dt.days // 7 + 1).astype(int)
o["post_launch"] = o.ts_ist >= LAUNCH
o["on_time"] = o.delivered_minutes <= o.promised_minutes
o["rider_cost"] = o.hour.map(cost)
o["packaging_cost"] = cs["packaging_cost_per_order"]
o["net_revenue"] = cs["gross_margin_on_goods"] * (o.gmv - o.discount) + o.delivery_fee
o["margin_pre_store"] = o.net_revenue - o.rider_cost - o.packaging_cost
exp = pd.read_csv(RAW / "experiment_assignment.csv")
o = o.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
o = o.drop(columns=["is_refund", "is_test", "store_city", "created_at"])
o.to_parquet(OUT / "orders_clean.parquet", index=False)
st.to_parquet(OUT / "stores.parquet", index=False)

log.insert(0, dict(issue="RAW orders.csv", rows_before=n0, rows_after=n0, rows_affected=None, fix="starting point"))
log.append(dict(issue="FINAL clean delivered orders", rows_before=n0, rows_after=len(o), rows_affected=n0 - len(o), fix="one row per delivered, non-test, de-duplicated order"))
pd.DataFrame(log).to_csv("reports/dq_log.csv", index=False)
print(pd.DataFrame(log).to_string())

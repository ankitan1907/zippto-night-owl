"""
analysis.py — Zippto Night Owl
Reads raw + processed files, computes all 12 challenge answers + supporting
analyses, writes outputs/answers.csv and supporting CSVs that app.py reads.

Run:  python analysis.py
"""

import json
from pathlib import Path
import pandas as pd

# ──────────────────────────────────────────────────────────────
#  PATHS
# ──────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data" / "processed"
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ──────────────────────────────────────────────────────────────
#  LOAD
# ──────────────────────────────────────────────────────────────
orders      = pd.read_csv(DATA_DIR / "cleaned_transactions.csv")
delivered   = pd.read_csv(DATA_DIR / "delivered_orders.csv")
refunds     = pd.read_csv(DATA_DIR / "refunds.csv")
cancelled   = pd.read_csv(DATA_DIR / "cancelled_orders.csv")
stores      = pd.read_csv(BASE_DIR / "stores.csv")
customers   = pd.read_csv(BASE_DIR / "customers.csv")
experiment  = pd.read_csv(BASE_DIR / "experiment_assignment.csv")
rider_costs = pd.read_csv(BASE_DIR / "cost_rider_by_hour.csv")
raw_orders  = pd.read_csv(BASE_DIR / "orders.csv")

with open(BASE_DIR / "cost_sheet.json") as f:
    cost_sheet = json.load(f)

# ──────────────────────────────────────────────────────────────
#  TIMESTAMPS  (do not blindly pass utc=True)
# ──────────────────────────────────────────────────────────────
def ensure_ist(series: pd.Series) -> pd.Series:
    """Return a tz-aware Asia/Kolkata Series from naive or tz-aware input."""
    s = pd.to_datetime(series, errors="coerce", utc=True)
    return s.dt.tz_convert("Asia/Kolkata")

delivered["created_at_ist"] = ensure_ist(delivered["created_at_ist"])
refunds["created_at_ist"]   = ensure_ist(refunds["created_at_ist"])
orders["created_at_ist"]    = ensure_ist(orders["created_at_ist"])

print("Delivered hour sample (first 5):",
      delivered["created_at_ist"].dt.hour.head().tolist())

# ──────────────────────────────────────────────────────────────
#  NIGHT / DAY + LAUNCH FILTER
# ──────────────────────────────────────────────────────────────
LAUNCH_DATE = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

delivered["hour"]     = delivered["created_at_ist"].dt.hour
delivered["is_night"] = delivered["hour"].between(0, 3)

since_launch = delivered[delivered["created_at_ist"] >= LAUNCH_DATE].copy()

print(f"\nAll delivered orders:            {len(delivered):,}")
print(f"Delivered orders since launch:   {len(since_launch):,}")
print(f"Night orders since launch:       {int(since_launch['is_night'].sum()):,}")
print(f"Day orders since launch:         {int((~since_launch['is_night']).sum()):,}")

# ──────────────────────────────────────────────────────────────
#  Q1
# ──────────────────────────────────────────────────────────────
q1_total_delivered = len(delivered)
print(f"\nQ1. Total delivered orders: {q1_total_delivered:,}")

# ──────────────────────────────────────────────────────────────
#  REFUND LINKING (shared)
# ──────────────────────────────────────────────────────────────
refund_summary = (
    refunds.groupby("original_order_id")["gmv"]
    .sum()
    .reset_index()
    .rename(columns={"original_order_id": "order_id", "gmv": "refund_gmv"})
)

# ──────────────────────────────────────────────────────────────
#  Q2  Net GMV by city since launch
# ──────────────────────────────────────────────────────────────
city_orders = since_launch[["order_id", "city", "gmv"]].merge(
    refund_summary, on="order_id", how="left"
)
city_orders["refund_gmv"] = city_orders["refund_gmv"].fillna(0)
city_orders["net_gmv"]    = city_orders["gmv"] + city_orders["refund_gmv"]
city_gmv = city_orders.groupby("city")["net_gmv"].sum().sort_values(ascending=False)

print("\nQ2. Net GMV by city since launch:")
for c, v in city_gmv.items():
    print(f"    {c}: ₹{v:,.2f}")

# ──────────────────────────────────────────────────────────────
#  Q3  Night share since launch
# ──────────────────────────────────────────────────────────────
night_count  = int(since_launch["is_night"].sum())
total_count  = len(since_launch)
night_share  = night_count / total_count * 100
print(f"\nQ3. Night share since launch: {night_share:.2f}%  "
      f"({night_count:,} / {total_count:,})")

# ──────────────────────────────────────────────────────────────
#  Q4  Night vs day AOV
# ──────────────────────────────────────────────────────────────
night_aov = since_launch.loc[ since_launch["is_night"], "gmv"].mean()
day_aov   = since_launch.loc[~since_launch["is_night"], "gmv"].mean()
print(f"\nQ4. AOV — night: ₹{night_aov:.2f} | day: ₹{day_aov:.2f}")

# ──────────────────────────────────────────────────────────────
#  Q5  On-time %  (record the missing-time rule explicitly)
# ──────────────────────────────────────────────────────────────
valid_delivery = since_launch.dropna(subset=["delivered_minutes", "promised_minutes"]).copy()
rows_dropped_q5 = len(since_launch) - len(valid_delivery)
valid_delivery["on_time"] = valid_delivery["delivered_minutes"] <= valid_delivery["promised_minutes"]

night_on_time = valid_delivery.loc[ valid_delivery["is_night"], "on_time"].mean() * 100
day_on_time   = valid_delivery.loc[~valid_delivery["is_night"], "on_time"].mean() * 100

print(f"\nQ5. On-time % — night: {night_on_time:.2f}% | day: {day_on_time:.2f}%")
print(f"    Rows excluded for missing delivery/promise minutes: {rows_dropped_q5}")
print("    Note: night promise is 15 min vs 10 min in the day — "
      "higher on-time % does NOT mean faster delivery.")

# ──────────────────────────────────────────────────────────────
#  Q6  Contribution margin per order
# ──────────────────────────────────────────────────────────────
gross_margin   = cost_sheet["gross_margin_on_goods"]      # 0.22
packaging_cost = cost_sheet["packaging_cost_per_order"]   # 7

cm_orders = since_launch.merge(refund_summary, on="order_id", how="left")
cm_orders["refund_gmv"] = cm_orders["refund_gmv"].fillna(0)

cm_orders["net_revenue"] = (
    gross_margin * (cm_orders["gmv"] - cm_orders["discount"] + cm_orders["refund_gmv"])
    + cm_orders["delivery_fee"]
)

assert "hour" in cm_orders.columns, "hour column missing before rider-cost merge"
cm_orders = cm_orders.merge(
    rider_costs[["hour", "rider_cost_per_order"]], on="hour", how="left"
)

cm_orders["variable_contribution"] = (
    cm_orders["net_revenue"]
    - cm_orders["rider_cost_per_order"]
    - packaging_cost
)

# Fixed night-store cost (all store-nights, including zero-order store-nights)
night_enabled_stores = stores[
    stores["night_enabled"].astype(str).str.lower().isin(["true", "1", "yes"])
]
last_date       = delivered["created_at_ist"].max().normalize()
calendar_nights = len(pd.date_range(start=LAUNCH_DATE.normalize(), end=last_date, freq="D"))

night_store_cost_total = (
    len(night_enabled_stores)
    * calendar_nights
    * cost_sheet["night_store_cost_per_store_per_night_inr"]
)

night_cm_orders = cm_orders[ cm_orders["is_night"]]
day_cm_orders   = cm_orders[~cm_orders["is_night"]]

night_total_cm  = night_cm_orders["variable_contribution"].sum() - night_store_cost_total
day_total_cm    = day_cm_orders["variable_contribution"].sum()

night_cm_per_order = night_total_cm / len(night_cm_orders)
day_cm_per_order   = day_total_cm   / len(day_cm_orders)

print(f"\nQ6. Contribution margin per order")
print(f"    Night orders:              {len(night_cm_orders):,}")
print(f"    Day orders:                {len(day_cm_orders):,}")
print(f"    Night-enabled stores:      {len(night_enabled_stores)}")
print(f"    Calendar nights:           {calendar_nights}")
print(f"    Total night store cost:    ₹{night_store_cost_total:,.2f}")
print(f"    Night CM / order:          ₹{night_cm_per_order:.2f}")
print(f"    Day CM / order:            ₹{day_cm_per_order:.2f}")
print(f"    Night total (after fixed): ₹{night_total_cm:,.2f}")

# ──────────────────────────────────────────────────────────────
#  Q7  City-level night contribution
# ──────────────────────────────────────────────────────────────
city_night = cm_orders[cm_orders["is_night"]].copy()

city_variable   = city_night.groupby("city")["variable_contribution"].sum()
city_order_cnt  = city_night.groupby("city")["order_id"].count()
night_store_cnt = night_enabled_stores.groupby("city")["store_id"].nunique()

city_store_cost = night_store_cnt * calendar_nights * cost_sheet[
    "night_store_cost_per_store_per_night_inr"
]

city_cm = pd.DataFrame({
    "variable_contribution": city_variable,
    "night_orders":          city_order_cnt,
}).fillna(0)

city_cm["store_cost"] = city_store_cost.reindex(city_cm.index).fillna(0)
city_cm["total_contribution"]    = city_cm["variable_contribution"] - city_cm["store_cost"]
city_cm["contribution_per_order"] = city_cm["total_contribution"] / city_cm["night_orders"]
city_cm["order_share_pct"]       = city_cm["night_orders"] / city_cm["night_orders"].sum() * 100

city_cm["variable_cm_per_order"] = (
    city_cm["variable_contribution"] / city_cm["night_orders"]
)
city_cm["actual_orders_per_store_night"] = (
    city_cm["night_orders"] / (night_store_cnt.reindex(city_cm.index) * calendar_nights)
)
city_cm["breakeven_orders_per_store_night"] = (
    cost_sheet["night_store_cost_per_store_per_night_inr"]
    / city_cm["variable_cm_per_order"]
)
city_cm["extra_orders_needed"] = (
    city_cm["breakeven_orders_per_store_night"]
    - city_cm["actual_orders_per_store_night"]
).round(2)

city_cm = city_cm.sort_values("contribution_per_order")
print("\nQ7. City-level night contribution per order:")
print(city_cm[["night_orders", "store_cost", "contribution_per_order"]].round(2))
print(f"\n    Worst city by CM/order: {city_cm['contribution_per_order'].idxmin()}")
print(f"    CM/order:               ₹{city_cm['contribution_per_order'].min():.2f}")

# ──────────────────────────────────────────────────────────────
#  Q8  Night repeat rate
# ──────────────────────────────────────────────────────────────
night_customer_counts = (
    since_launch[since_launch["is_night"]]
    .groupby("customer_id")["order_id"].count()
)
night_customers        = len(night_customer_counts)
repeat_night_customers = int((night_customer_counts >= 2).sum())
night_repeat_rate      = repeat_night_customers / night_customers * 100

print(f"\nQ8. Night repeat rate: {night_repeat_rate:.2f}%  "
      f"({repeat_night_customers:,} / {night_customers:,})")

# ──────────────────────────────────────────────────────────────
#  Q9  Refund rate: night vs day
# ──────────────────────────────────────────────────────────────
refund_orders = since_launch[["order_id", "is_night", "gmv"]].merge(
    refund_summary, on="order_id", how="left"
)
refund_orders["refund_gmv"]    = refund_orders["refund_gmv"].fillna(0)
refund_orders["refund_amount"] = refund_orders["refund_gmv"].abs()

night_refunds = refund_orders[ refund_orders["is_night"]]
day_refunds   = refund_orders[~refund_orders["is_night"]]

night_refund_rate = night_refunds["refund_amount"].sum() / night_refunds["gmv"].sum() * 100
day_refund_rate   = day_refunds["refund_amount"].sum()   / day_refunds["gmv"].sum()   * 100

print(f"\nQ9. Refund rate — night: {night_refund_rate:.2f}% | day: {day_refund_rate:.2f}%")

# ──────────────────────────────────────────────────────────────
#  Q10  Duplicate rows removed  (auto-detect ID column)
# ──────────────────────────────────────────────────────────────
raw_rows = len(raw_orders)
print(f"\nQ10. Raw orders columns: {list(raw_orders.columns)}")

# Find the transaction-ID column in the raw file (name varies by export)
id_candidates = ["transaction_id", "order_id", "txn_id", "id"]
id_col = next((c for c in id_candidates if c in raw_orders.columns), None)
if id_col is None:
    # fall back to any column containing 'id' (case-insensitive)
    id_col = next((c for c in raw_orders.columns if "id" in c.lower()), None)
if id_col is None:
    raise KeyError(f"No transaction-ID column found in orders.csv. "
                   f"Columns: {list(raw_orders.columns)}")
print(f"     Using ID column: {id_col}")

# Find the test flag column (optional)
test_col = None
for cand in ["is_test", "test", "test_flag", "is_test_order"]:
    if cand in raw_orders.columns:
        test_col = cand
        break

if test_col:
    non_test = raw_orders[~raw_orders[test_col].astype(str).str.lower()
                          .isin(["true", "1", "yes"])].copy()
    print(f"     Using test-flag column: {test_col}")
else:
    non_test = raw_orders.copy()
    print("     No test-flag column found — assuming no test rows in raw file")

test_rows_removed = raw_rows - len(non_test)
deduped = non_test.drop_duplicates(subset=id_col, keep="first")
duplicate_rows_removed = len(non_test) - len(deduped)

print(f"     Raw rows:             {raw_rows:,}")
print(f"     Test rows removed:    {test_rows_removed:,}")
print(f"     After test filtering: {len(non_test):,}")
print(f"     Duplicate rows removed (after test exclusion): "
      f"{duplicate_rows_removed:,}")

# ──────────────────────────────────────────────────────────────
#  Q11  Raw rows with UTC timestamps  (auto-detect timestamp column)
# ──────────────────────────────────────────────────────────────
ts_candidates = ["created_at", "created_at_ist", "timestamp", "order_time",
                 "created", "ts"]
ts_col = next((c for c in ts_candidates if c in raw_orders.columns), None)
if ts_col is None:
    ts_col = next((c for c in raw_orders.columns
                   if "created" in c.lower() or "time" in c.lower()), None)
if ts_col is None:
    raise KeyError(f"No timestamp column found in orders.csv. "
                   f"Columns: {list(raw_orders.columns)}")

utc_rows = raw_orders[ts_col].astype(str).str.contains(
    r"Z$|\+00:00$", regex=True).sum()
print(f"\nQ11. Using timestamp column: {ts_col}")
print(f"     Raw rows with UTC timestamps: {int(utc_rows):,}")

# ──────────────────────────────────────────────────────────────
#  Q12  Free-delivery experiment
# ──────────────────────────────────────────────────────────────
night_orders_by_customer = (
    since_launch[since_launch["is_night"]]
    .groupby("customer_id")["order_id"].count()
    .reset_index(name="night_orders")
)

experiment_results = experiment.merge(
    night_orders_by_customer, on="customer_id", how="left"
)
experiment_results["night_orders"] = experiment_results["night_orders"].fillna(0)

group_results = (
    experiment_results.groupby("experiment_group")
    .agg(assigned_users=("customer_id", "nunique"),
         total_night_orders=("night_orders", "sum"))
)
group_results["orders_per_user"] = (
    group_results["total_night_orders"] / group_results["assigned_users"]
)

free_rate    = group_results.loc["free_delivery", "orders_per_user"]
control_rate = group_results.loc["control", "orders_per_user"]
lift         = (free_rate / control_rate - 1) * 100

print(f"\nQ12. Free-delivery experiment:")
print(group_results.round(4))
print(f"     Free-delivery orders/user: {free_rate:.4f}")
print(f"     Control orders/user:       {control_rate:.4f}")
print(f"     Observed lift:             +{lift:.2f}%")

# ──────────────────────────────────────────────────────────────
#  SUPPORTING ANALYSES  (for dashboard pages)
# ──────────────────────────────────────────────────────────────

# Delivery efficiency: night vs day
delivery_comparison = (
    since_launch.groupby("is_night")
    .agg(total_orders=("order_id", "count"),
         average_delivery_time=("delivered_minutes", "mean"),
         median_delivery_time=("delivered_minutes", "median"),
         average_promised_time=("promised_minutes", "mean"))
)
delivery_comparison.index = ["Day", "Night"]

# Hourly delivery (all hours, for hourly page)
since_launch["on_time"] = since_launch["delivered_minutes"] <= since_launch["promised_minutes"]
hourly_delivery = (
    since_launch.groupby("hour")
    .agg(total_orders=("order_id", "count"),
         average_delivery_time=("delivered_minutes", "mean"),
         on_time_rate=("on_time", "mean"))
)
hourly_delivery["on_time_rate"] *= 100

# Hourly night economics (hours 0-3 only)
night_hour_analysis = (
    cm_orders[cm_orders["is_night"]]
    .groupby("hour")
    .agg(total_orders=("order_id", "count"),
         average_order_value=("gmv", "mean"),
         average_rider_cost=("rider_cost_per_order", "mean"),
         average_discount=("discount", "mean"),
         average_contribution=("variable_contribution", "mean"),
         total_contribution=("variable_contribution", "sum"))
)

# Discount impact at night
night_orders_d = cm_orders[cm_orders["is_night"]].copy()
night_orders_d["discount_group"] = night_orders_d["discount"].apply(
    lambda x: "Discounted" if x > 0 else "No Discount"
)
discount_analysis = (
    night_orders_d.groupby("discount_group")
    .agg(total_orders=("order_id", "count"),
         average_order_value=("gmv", "mean"),
         average_discount=("discount", "mean"),
         average_contribution=("variable_contribution", "mean"),
         total_contribution=("variable_contribution", "sum"))
)

# Repeat rate by discount usage
customer_discount = (
    night_orders_d.groupby("customer_id")
    .agg(total_night_orders=("order_id", "count"),
         discounted_orders=("discount", lambda x: (x > 0).sum()))
)
customer_discount["customer_type"] = customer_discount["discounted_orders"].apply(
    lambda x: "Used Discount" if x > 0 else "No Discount"
)
customer_discount["is_repeat"] = customer_discount["total_night_orders"] >= 2
repeat_analysis = (
    customer_discount.groupby("customer_type")
    .agg(customers=("total_night_orders", "count"),
         repeat_customers=("is_repeat", "sum"),
         repeat_rate=("is_repeat", "mean"))
)
repeat_analysis["repeat_rate"] *= 100

# Store-level night performance + break-even
night_store_analysis = (
    cm_orders[cm_orders["is_night"]]
    .groupby(["store_id", "city"])
    .agg(night_orders=("order_id", "count"),
         variable_contribution=("variable_contribution", "sum"))
    .reset_index()
)
night_store_analysis = night_store_analysis.merge(
    night_enabled_stores[["store_id"]], on="store_id", how="inner"
)
night_store_analysis["store_cost"] = (
    calendar_nights * cost_sheet["night_store_cost_per_store_per_night_inr"]
)
night_store_analysis["total_contribution"] = (
    night_store_analysis["variable_contribution"] - night_store_analysis["store_cost"]
)
night_store_analysis["contribution_per_order"] = (
    night_store_analysis["total_contribution"] / night_store_analysis["night_orders"]
)
night_store_analysis["variable_contribution_per_order"] = (
    night_store_analysis["variable_contribution"] / night_store_analysis["night_orders"]
)
night_store_analysis["actual_orders_per_night"] = (
    night_store_analysis["night_orders"] / calendar_nights
)
night_store_analysis["required_orders_per_night"] = (
    cost_sheet["night_store_cost_per_store_per_night_inr"]
    / night_store_analysis["variable_contribution_per_order"]
)
night_store_analysis["additional_orders_needed"] = (
    night_store_analysis["required_orders_per_night"]
    - night_store_analysis["actual_orders_per_night"]
).round(2)

# ──────────────────────────────────────────────────────────────
#  WRITE OUTPUTS
# ──────────────────────────────────────────────────────────────
answers = pd.DataFrame([
    {"Q": "Q1",  "Metric": "Total delivered orders",
     "Answer": f"{q1_total_delivered:,}"},
    {"Q": "Q2",  "Metric": "Net GMV by city since launch",
     "Answer": "; ".join(f"{c} ₹{v:,.0f}" for c, v in city_gmv.items())},
    {"Q": "Q3",  "Metric": "Night share since launch",
     "Answer": f"{night_share:.2f}%"},
    {"Q": "Q4",  "Metric": "Night vs day AOV",
     "Answer": f"₹{night_aov:.2f} vs ₹{day_aov:.2f}"},
    {"Q": "Q5",  "Metric": "On-time % (night vs day)",
     "Answer": f"{night_on_time:.2f}% vs {day_on_time:.2f}% "
               f"(promise 15 vs 10 min)"},
    {"Q": "Q6",  "Metric": "Contribution/order (night vs day)",
     "Answer": f"−₹{abs(night_cm_per_order):.2f} vs +₹{day_cm_per_order:.2f}"},
    {"Q": "Q7",  "Metric": "Worst city by CM/order",
     "Answer": f"{city_cm['contribution_per_order'].idxmin()} "
               f"−₹{abs(city_cm['contribution_per_order'].min()):.2f}/order"},
    {"Q": "Q8",  "Metric": "Night repeat rate",
     "Answer": f"{night_repeat_rate:.2f}% "
               f"({repeat_night_customers:,}/{night_customers:,})"},
    {"Q": "Q9",  "Metric": "Refund rate (night vs day)",
     "Answer": f"{night_refund_rate:.2f}% vs {day_refund_rate:.2f}%"},
    {"Q": "Q10", "Metric": "Duplicate transaction rows removed",
     "Answer": f"{duplicate_rows_removed:,} (after test rows excluded)"},
    {"Q": "Q11", "Metric": "Rows with UTC timestamps",
     "Answer": f"{int(utc_rows):,}"},
    {"Q": "Q12", "Metric": "Free-delivery lift (orders/user)",
     "Answer": f"+{lift:.2f}%"},
])
answers.to_csv(OUTPUT_DIR / "answers.csv", index=False)

city_cm.reset_index().to_csv(OUTPUT_DIR / "city_cm.csv", index=False)
night_store_analysis.to_csv(OUTPUT_DIR / "store_breakeven.csv", index=False)
night_hour_analysis.reset_index().to_csv(OUTPUT_DIR / "hourly_night.csv", index=False)
hourly_delivery.reset_index().to_csv(OUTPUT_DIR / "hourly_delivery.csv", index=False)
discount_analysis.reset_index().to_csv(OUTPUT_DIR / "discount_analysis.csv", index=False)
repeat_analysis.reset_index().to_csv(OUTPUT_DIR / "repeat_analysis.csv", index=False)
group_results.reset_index().to_csv(OUTPUT_DIR / "experiment_results.csv", index=False)
delivery_comparison.reset_index().to_csv(OUTPUT_DIR / "night_vs_day.csv", index=False)

headline = {
    "q1": q1_total_delivered,
    "q3": round(night_share, 2),
    "q4_night": round(night_aov, 2), "q4_day": round(day_aov, 2),
    "q5_night": round(night_on_time, 2), "q5_day": round(day_on_time, 2),
    "q6_night": round(night_cm_per_order, 2), "q6_day": round(day_cm_per_order, 2),
    "q7_worst_city": city_cm["contribution_per_order"].idxmin(),
    "q7_worst_cm": round(city_cm["contribution_per_order"].min(), 2),
    "q8": round(night_repeat_rate, 2),
    "q8_active": night_customers, "q8_repeat": repeat_night_customers,
    "q9_night": round(night_refund_rate, 2), "q9_day": round(day_refund_rate, 2),
    "q10": int(duplicate_rows_removed), "q11": int(utc_rows),
    "q12_lift": round(lift, 2),
    "night_orders": night_count,
    "night_loss": round(night_total_cm, 2),
    "night_fixed_total": round(night_store_cost_total, 2),
    "stores": int(len(night_enabled_stores)),
    "nights": int(calendar_nights),
}
with open(OUTPUT_DIR / "headline.json", "w") as f:
    json.dump(headline, f, indent=2)

print("\n✅ Wrote outputs/: answers.csv, city_cm.csv, store_breakeven.csv, "
      "hourly_night.csv, hourly_delivery.csv, discount_analysis.csv, "
      "repeat_analysis.csv, experiment_results.csv, night_vs_day.csv, headline.json")
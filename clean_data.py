import pandas as pd
import json
from pathlib import Path

# Project folders
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data" / "processed"
OUTPUT_DIR = BASE_DIR / "outputs"

# Create folders if they don't exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Load original datasets
orders = pd.read_csv(BASE_DIR / "orders.csv")
customers = pd.read_csv(BASE_DIR / "customers.csv")
stores = pd.read_csv(BASE_DIR / "stores.csv")
riders = pd.read_csv(BASE_DIR / "riders.csv")
experiment = pd.read_csv(BASE_DIR / "experiment_assignment.csv")

print("All datasets loaded successfully!")
print("Orders:", orders.shape)
print("Customers:", customers.shape)
print("Stores:", stores.shape)
print("Riders:", riders.shape)
print("Experiment:", experiment.shape)

# ----------------------------------------
# STEP 1: REMOVE TEST ORDERS
# ----------------------------------------

initial_rows = len(orders)

orders = orders[~orders["is_test"]].copy()

test_rows_removed = initial_rows - len(orders)

print("\n--- TEST ORDER CLEANING ---")
print("Test rows removed:", test_rows_removed)


# ----------------------------------------
# STEP 2: REMOVE DUPLICATE TRANSACTIONS
# ----------------------------------------

before_deduplication = len(orders)

orders = orders.drop_duplicates(
    subset="order_id",
    keep="first"
).copy()

duplicates_removed = before_deduplication - len(orders)

print("\n--- DUPLICATE CLEANING ---")
print("Duplicate transaction rows removed:", duplicates_removed)
print("Remaining unique transaction IDs:", orders["order_id"].nunique())


# ----------------------------------------
# STEP 3: NORMALIZE CITY NAMES
# ----------------------------------------

city_mapping = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

orders["city"] = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

print("\n--- CITY CLEANING ---")
print("Missing normalized cities:", orders["city"].isna().sum())
print("Final cities:", sorted(orders["city"].dropna().unique()))


# ----------------------------------------
# STEP 4: CONVERT TIMESTAMPS TO IST
# ----------------------------------------

orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

app_mask = orders["source_system"] == "app"
legacy_mask = orders["source_system"] == "legacy_pos"

# App timestamps are already in IST but have no timezone information
app_times = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    format="mixed",
    errors="coerce"
)

orders.loc[app_mask, "created_at_ist"] = (
    app_times.dt.tz_localize("Asia/Kolkata")
)

# Legacy POS timestamps are in UTC
legacy_times = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    format="mixed",
    utc=True,
    errors="coerce"
)

orders.loc[legacy_mask, "created_at_ist"] = (
    legacy_times.dt.tz_convert("Asia/Kolkata")
)

invalid_timestamps = orders["created_at_ist"].isna().sum()

print("\n--- TIMESTAMP CLEANING ---")
print("Invalid timestamps:", invalid_timestamps)


# ----------------------------------------
# STEP 5: SEPARATE TRANSACTION TYPES
# ----------------------------------------

delivered_orders = orders[
    orders["status"] == "DELIVERED"
].copy()

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

cancelled_orders = orders[
    orders["status"] == "CANCELLED"
].copy()

# Link refund transactions to original orders
refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

print("\n--- TRANSACTION BREAKDOWN ---")
print("Delivered:", len(delivered_orders))
print("Refunds:", len(refunds))
print("Cancelled:", len(cancelled_orders))


# ----------------------------------------
# STEP 6: SAVE CLEANED DATASETS
# ----------------------------------------

orders.to_csv(DATA_DIR / "cleaned_transactions.csv", index=False)

delivered_orders.to_csv(
    DATA_DIR / "delivered_orders.csv",
    index=False
)

refunds.to_csv(
    DATA_DIR / "refunds.csv",
    index=False
)

cancelled_orders.to_csv(
    DATA_DIR / "cancelled_orders.csv",
    index=False
)

print("\n--- FILES SAVED ---")
print("Cleaned datasets saved in:", DATA_DIR)

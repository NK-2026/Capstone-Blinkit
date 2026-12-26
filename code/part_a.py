import os 
import sys
import numpy as np
import pandas as pd
from scipy import stats
import scipy

sys.path.insert(0, ".")

print("pandas:", pd.__version__, "| numpy:", np.__version__, "| scipy:", scipy.__version__)
with open("requirements.txt", "w") as f:
    f.write("pandas:" +  pd.__version__ + "\nnumpy:" +  np.__version__ + "\nscipy:" +  scipy.__version__ + "\n")

from helpers import load_csv

raw = load_csv("data/orders_raw.csv")
row_count = len(raw)
items_sum = int(raw["items"].sum())
store_sum = int(raw["store_id"].sum())

lines = [
    f"orders_raw.csv rows = {row_count}",
    f"sum of items = {items_sum}",
    f"sum of store_id = {store_sum}",
]

with open("outputs/fingerprint.txt", "w") as f:
    f.write("\n".join(lines) + "\n")

print("\n".join(lines))

from helpers import count_distinct, drop_exact_duplicates, fmt, load_csv
CLUSTER_MAP = {
    "andheri": "Andheri",
    "andheri w": "Andheri",
    "powai": "Powai",
    "thane": "Thane",
    "koramangala": "Koramangala",
    "kormangala": "Koramangala",
    "whitefield": "Whitefield",
    "white field": "Whitefield",
    "hsr": "HSR Layout",
    "hsr layout": "HSR Layout",
}

def standardise_cluster(value):
    if pd.isna(value):
        return value
    key = str(value).strip().lower()
    return CLUSTER_MAP.get(key, str(value).strip())

def standardise_category(value):
    if pd.isna(value):
        return value
    words = str(value).strip().lower().split()
    converted = ["&" if word == "and" else word for word in words]
    return " ".join(converted).title()

def extract_hour(ts):
    return int(str(ts)[11:13])

def hour_to_band(hour):
    if 6 <= hour <= 10:
        return "Morning"
    if 11 <= hour <= 14:
        return "Lunch"
    if 15 <= hour <= 18:
        return "Afternoon"
    if 19 <= hour <= 22:
        return "Evening"
    return "Other"

def clean_orders(raw_df):
    raw_rows = int(len(raw_df))

    # 1: Duplicates
    deduped = drop_exact_duplicates(raw_df).copy()
    rows_after_dedupe = int(len(deduped))
    duplicate_rows_dropped = int(raw_rows - rows_after_dedupe)

    # 2: Count the defects
    blank_delivery_min = int(deduped['delivery_min'].isna().sum())
    impossible_delivery = int((deduped['delivery_min'] > 90).sum())
    impossible_distance = int((deduped['distance_km'] > 10).sum())
    distinct_cluster_spellings_before = count_distinct(deduped['cluster'])
    distinct_category_spellings_before = count_distinct(deduped['category'])

    # 3: Standardise the text
    deduped['cluster'] = deduped['cluster'].map(standardise_cluster)
    deduped['category'] = deduped['category'].map(standardise_category)
    distinct_cluster_after = count_distinct(deduped['cluster'])
    distinct_category_after = count_distinct(deduped['category'])

    # 4: Impossible values
    median_valid_delivery = float(deduped.loc[deduped["delivery_min"].notna() & (deduped["delivery_min"] <= 90), 'delivery_min'].median())
    median_valid_distance = float(deduped.loc[deduped["distance_km"].notna() & (deduped["distance_km"] <= 10), 'distance_km'].median())
    deduped.loc[deduped["delivery_min"] > 90, "delivery_min"] = median_valid_delivery
    deduped.loc[deduped["distance_km"] > 10, "distance_km"] = median_valid_distance

    # 5: Blank delivery times
    clean_df = deduped.dropna(subset=["delivery_min"]).copy()
    rows_clean = int(len(clean_df))

    # 6: Derived columns
    clean_df["order_date"] = pd.to_datetime(clean_df["order_ts"]).dt.normalize()
    clean_df["order_hour"] = clean_df["order_ts"].map(extract_hour)
    clean_df["band"] = clean_df["order_hour"].map(hour_to_band)
    distinct_order_dates = count_distinct(clean_df['order_date'])
    orders_mumbai = int((clean_df["city"] == "Mumbai").sum())
    orders_bengaluru = int((clean_df["city"] == "Bengaluru").sum())
    clean_df["on_time"] = (clean_df["delivery_min"] <= 10).astype(int)
    on_time_pct = float(clean_df["on_time"].mean() * 100)
    clean_df["on_time_strict"] = (clean_df["delivery_min"] < 10).astype(int)
    on_time_pct_strict = float(clean_df["on_time_strict"].mean() * 100)
    mean_delivery_min = float(clean_df['delivery_min'].mean())
    median_delivery_min = float(clean_df['delivery_min'].median())
    clean_df["fruits_veg"] = (clean_df["category"] == "Fruits & Vegetables").astype(int)
    fruits_veg_orders = int(clean_df["fruits_veg"].sum())
    clean_df["evening_peak"] = (clean_df["band"] == "Evening").astype(int)
    evening_peak_orders = int(clean_df["evening_peak"].sum())

    results = {
        "raw_rows": raw_rows,
        "duplicate_rows": duplicate_rows_dropped,
        "rows_after_dedupe": rows_after_dedupe,
        "blank_delivery_min": blank_delivery_min,
        "impossible_delivery": impossible_delivery,
        "impossible_distance": impossible_distance,
        "distinct_cluster_spellings_before": distinct_cluster_spellings_before,
        "distinct_category_spellings_before": distinct_category_spellings_before,
        "distinct_cluster_after": distinct_cluster_after,
        "distinct_category_after": distinct_category_after,
        "median_valid_delivery": median_valid_delivery,
        "median_valid_distance": median_valid_distance,
        "rows_clean": rows_clean,
        "distinct_order_dates": distinct_order_dates,
        "orders_mumbai": orders_mumbai,
        "orders_bengaluru": orders_bengaluru,
        "on_time_pct": on_time_pct,
        "on_time_pct_strict": on_time_pct_strict,
        "mean_delivery_min": mean_delivery_min,
        "median_delivery_min": median_delivery_min,
        "fruits_veg_orders": fruits_veg_orders,
        "evening_peak_orders": evening_peak_orders
        }

    return clean_df, results

def write_results(results, out_path="outputs/part_a_results.txt"):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    lines = [f"{key} {fmt(value)}" for key, value in results.items()]
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    raw_df = load_csv("data/orders_raw.csv")
    _, part_a_results = clean_orders(raw_df)
    write_results(part_a_results)
    with open("outputs/part_a_results.txt") as f:
        print(f.read())

            
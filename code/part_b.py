import os
import sys
import pandas as pd

sys.path.insert(0, ".")

from code.part_a import clean_orders
from helpers import fmt, load_csv, welch_test

ALPHA = 0.05

def summarise_group(df, key_col):
    grouped = df.groupby(key_col)
    orders = grouped["on_time"].count()
    on_time_pct = grouped["on_time"].mean() * 100
    mean_delivery_min = grouped["delivery_min"].mean()
    out = pd.DataFrame(
        {
            "orders": orders,
            "on_time_pct": on_time_pct,
            "mean_delivery_min": mean_delivery_min,
        }
    )
    out["orders"] = out["orders"].astype(int)
    return out.sort_values(by="on_time_pct", ascending=True)

def run_part_b(clean_df):
    df = clean_df.copy()
    df["cell"] = df["cluster"] + " | " + df["band"]
    return summarise_group(df, "cell")

    cell_all = summarise_group(df, "cell")
    cell_table = cell_all[cell_all["orders"] >= 150].copy()
    band_table = summarise_group(df, "band")
    category_table = summarise_group(df, "category")
    cluster_table = summarise_group(df, "cluster")


    
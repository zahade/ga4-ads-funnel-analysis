"""
GA4 e-commerce funnel analysis on BigQuery (Google Merchandise Store public sample data).

Dataset: bigquery-public-data.ga4_obfuscated_sample_ecommerce (Nov 2020 - Jan 2021)
Runs the SQL files in ./sql/, writes CSVs and charts to ./output/.

First run opens a browser for Google sign-in and saves token.json.
Needs client_secret.json (OAuth desktop client) in the same folder.
"""
import os
import sys

import matplotlib.pyplot as plt
import pandas as pd
from google.auth.transport.requests import Request
from google.cloud import bigquery
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

PROJECT_ID = "ecommerce-analytics-514908"
SCOPES = ["https://www.googleapis.com/auth/bigquery"]
OUT = "output"

FUNNEL = ["session_start", "view_item", "add_to_cart", "begin_checkout", "purchase"]
FUNNEL_LABELS = ["Session start", "View item", "Add to cart", "Begin checkout", "Purchase"]


def get_credentials():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists("client_secret.json"):
                sys.exit("client_secret.json not found. See README for OAuth setup.")
            flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as f:
            f.write(creds.to_json())
    return creds


def run_sql(client, filename):
    with open(os.path.join("sql", filename), encoding="utf-8") as f:
        return client.query(f.read()).to_dataframe()


def add_rates(wide):
    wide = wide.copy()
    wide["view_rate_pct"] = (wide["view_item"] / wide["session_start"] * 100).round(1)
    wide["cart_rate_pct"] = (wide["add_to_cart"] / wide["view_item"] * 100).round(1)
    wide["checkout_rate_pct"] = (wide["begin_checkout"] / wide["add_to_cart"] * 100).round(1)
    wide["purchase_of_checkout_pct"] = (wide["purchase"] / wide["begin_checkout"] * 100).round(1)
    wide["overall_purchase_rate_pct"] = (wide["purchase"] / wide["session_start"] * 100).round(2)
    return wide


def pivot_funnel(df, dim, min_users=1000):
    wide = df.pivot_table(index=dim, columns="event_name", values="users", fill_value=0)
    wide = wide.reindex(columns=FUNNEL, fill_value=0)
    wide = wide[wide["session_start"] >= min_users]
    wide = add_rates(wide)
    return wide.sort_values("session_start", ascending=False).reset_index()


def plot_funnel(df):
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(df["stage"][::-1], df["users"][::-1], color="#3498db")
    for bar, (_, row) in zip(bars, df[::-1].iterrows()):
        label = f"{int(row['users']):,}"
        if pd.notna(row["step_conv_pct"]):
            label += f"  ({row['step_conv_pct']}% of previous)"
        ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2, " " + label, va="center", fontsize=10)
    ax.set_xlim(0, df["users"].max() * 1.4)
    ax.set_xlabel("Unique users")
    ax.set_title("GA4 E-Commerce Funnel (Nov 2020 - Jan 2021)", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(f"{OUT}/funnel.png", dpi=150, bbox_inches="tight")
    plt.close()


def plot_rate(df, label_col, title, filename):
    d = df.sort_values("overall_purchase_rate_pct")
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(d[label_col], d["overall_purchase_rate_pct"], color="#2ecc71")
    for bar, v in zip(bars, d["overall_purchase_rate_pct"]):
        ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2, f" {v}%", va="center", fontsize=10)
    ax.set_xlabel("Purchasers as % of users")
    ax.set_title(title, fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(f"{OUT}/{filename}", dpi=150, bbox_inches="tight")
    plt.close()


def main():
    os.makedirs(OUT, exist_ok=True)
    client = bigquery.Client(project=PROJECT_ID, credentials=get_credentials())

    # 1. Overall funnel
    f = run_sql(client, "01_funnel.sql").set_index("event_name").reindex(FUNNEL).reset_index()
    f["stage"] = FUNNEL_LABELS
    f["step_conv_pct"] = (f["users"] / f["users"].shift(1) * 100).round(1)
    f["drop_off_pct"] = (100 - f["step_conv_pct"]).round(1)
    f["overall_conv_pct"] = (f["users"] / f["users"].iloc[0] * 100).round(2)
    f.to_csv(f"{OUT}/funnel.csv", index=False)
    print("\n== Overall funnel ==")
    print(f[["stage", "users", "step_conv_pct", "drop_off_pct", "overall_conv_pct"]].to_string(index=False))
    plot_funnel(f)

    # 2. By acquisition channel, with revenue
    ch = pivot_funnel(run_sql(client, "02_funnel_by_channel.sql"), "channel")
    rev = run_sql(client, "04_revenue_by_channel.sql")
    ch = ch.merge(rev, on="channel", how="left")
    ch["aov_usd"] = (ch["revenue_usd"] / ch["orders"]).round(2)
    ch["revenue_per_user_usd"] = (ch["revenue_usd"] / ch["session_start"]).round(2)
    ch.to_csv(f"{OUT}/funnel_by_channel.csv", index=False)
    print("\n== Funnel by acquisition channel ==")
    print(ch.to_string(index=False))
    plot_rate(ch, "channel", "Purchase Rate by Acquisition Channel", "channel_purchase_rate.png")

    # 3. By device
    dv = pivot_funnel(run_sql(client, "03_funnel_by_device.sql"), "device")
    dv.to_csv(f"{OUT}/funnel_by_device.csv", index=False)
    print("\n== Funnel by device ==")
    print(dv.to_string(index=False))
    plot_rate(dv, "device", "Purchase Rate by Device", "device_purchase_rate.png")

    print(f"\nSaved CSVs and charts to ./{OUT}/")


if __name__ == "__main__":
    main()

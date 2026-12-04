# GA4 E-Commerce Funnel Analysis (BigQuery)
**Stack:** BigQuery SQL · Python · Pandas · Matplotlib
**Dataset:** [GA4 obfuscated sample e-commerce data](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset) (Google Merchandise Store, Nov 2020 – Jan 2021, public BigQuery dataset)

---

## Overview
Funnel and acquisition-channel analysis on real GA4 event data exported to BigQuery. The project queries raw GA4 events with SQL, measures conversion at each step from session start to purchase, compares acquisition channels and devices, and turns the findings into prioritised CRO recommendations.

All queries run against the public dataset in the BigQuery sandbox (no billing account required). Each query processes roughly 140 MB.

---

## Key Findings

**Overall funnel (unique users)**

| Stage | Users | % of previous step | Drop-off |
|-------|------:|-------------------:|---------:|
| Session start | 267,116 | – | – |
| View item | 61,252 | 22.9% | 77.1% |
| Add to cart | 12,545 | 20.5% | 79.5% |
| Begin checkout | 9,715 | 77.4% | 22.6% |
| Purchase | 4,419 | 45.5% | 54.5% |

Overall conversion from session to purchase is **1.65%**.

- **Biggest leak: users never reach a product.** 77% of users do not view a single item, so product discovery (navigation, search, landing pages) is the largest opportunity.
- **Second leak: checkout abandonment.** 54.5% of users who begin checkout do not purchase (5,296 users). Recovering 10% of them would add about 530 purchases, a 12% increase.
- **Referral is the strongest channel:** 1.89% purchase rate, 48.9% checkout completion and $1.40 revenue per user, against 1.19% and $0.87 for organic, the largest channel.
- **Paid search (cpc) underperforms:** 0.98% purchase rate, the lowest average order value ($63.45) and $0.54 revenue per user. It is the weakest of the main channels, so it is the first place to check landing pages and targeting.
- **Mobile converts as well as desktop** (1.71% vs 1.62%), so there is no mobile-specific conversion gap in this data.

**Funnel by acquisition channel**

| Channel | Users | Purchase rate | Checkout completion | AOV | Revenue / user |
|---------|------:|--------------:|--------------------:|----:|---------------:|
| organic | 111,346 | 1.19% | 40.1% | $77.40 | $0.87 |
| (none) / direct | 75,025 | 1.40% | 43.4% | $75.65 | $0.98 |
| referral | 54,380 | 1.89% | 48.9% | $76.83 | $1.40 |
| cpc | 15,450 | 0.98% | 39.0% | $63.45 | $0.54 |

---

## CRO Recommendations

| Priority | Finding | Recommendation |
|----------|---------|----------------|
| High | 77% of users never view a product | A/B test homepage product modules, category navigation and on-site search prominence; measure view-item rate |
| High | 54.5% checkout abandonment | Test guest checkout, fewer form fields, upfront shipping costs and abandoned-checkout emails; measure checkout completion |
| Medium | cpc has the lowest conversion and AOV | Audit paid-search landing pages and keyword intent; send traffic to category pages instead of the homepage |
| Medium | Referral converts best | Invest in the best referral partners and replicate their landing experience |

---

## Method and Limitations
- Funnel counts are **unique users who triggered each event** in the period. They are not a strict sequential funnel, because a user can skip steps, so step rates are approximate.
- Channel is the user's **first-touch traffic medium**. The `(data deleted)` group (users whose data was removed on request) is excluded from conclusions because its numbers are not representative.
- The sample dataset contains **no Google Ads cost data**, so cost per acquisition and ROAS cannot be calculated here. Paid spend analysis is covered in the Shopify + Meta pipeline project.
- The data covers three months of a demo store and is obfuscated, so absolute numbers are illustrative.

---

## Project Structure
```
ga4-ads-funnel-analysis/
├── sql/
│   ├── 01_funnel.sql
│   ├── 02_funnel_by_channel.sql
│   ├── 03_funnel_by_device.sql
│   └── 04_revenue_by_channel.sql
├── ga4_bigquery_funnel.py
├── requirements.txt
└── output/                     # CSVs and charts (generated)
```

## Setup & Usage
1. Create a Google Cloud project and an OAuth **Desktop app** client; save it as `client_secret.json`.
2. Set `PROJECT_ID` in `ga4_bigquery_funnel.py` to your project.
3. Install and run:
```bash
pip install -r requirements.txt
python ga4_bigquery_funnel.py
```
The first run opens a browser for Google sign-in. Results are written to `output/`.

## Tech Stack
- **BigQuery** – SQL over raw GA4 event data (nested `traffic_source`, `device`, `ecommerce` fields, wildcard tables)
- **Python / Pandas** – pivoting, conversion-rate calculations
- **Matplotlib** – funnel and channel charts

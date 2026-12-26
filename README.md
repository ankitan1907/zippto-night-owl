# 🌙 Zippto Night Owl — Business Intelligence & Analysis

**Data Analyst (Gen AI) Challenge · India AI Open · Round 2**

## 📌 Project Overview

Zippto launched midnight-to-4 AM delivery across four cities eight weeks ago. This project evaluates whether late-night orders are making or losing money after accounting for variable costs and allocated fixed night-store costs.

### Headline Result

Night delivery is currently loss-making overall, with an estimated loss of **₹7.15 lakh across 56 nights**, equivalent to **−₹24.36 per night order**.

Bengaluru and Mumbai are closest to break-even, while Hyderabad and Gurugram contribute approximately **78% of the total night loss**.

---

## 🔗 Project Links

- **Live Dashboard:** https://zippto-night-owl-hxnagnj2hrqt9jrrvcramb.streamlit.app
- **Project Report & CFO Memo:** https://docs.google.com/document/d/1W88GlSw8TP-5yRExFs54DvbFmOWZ1eiPSdNaLbo2NWM/edit?usp=sharing

---

## 📁 Repository Structure

```text
Zippto-Night-Owl/
│
├── clean_data.py              # Reproducible data-cleaning pipeline
├── analysis.py                # Analysis for all 12 challenge questions
├── app.py                     # Interactive Streamlit BI dashboard
├── requirements.txt           # Python dependencies
│
├── cost_sheet.json            # Financial assumptions
├── cost_rider_by_hour.csv     # Hourly rider cost assumptions
│
├── customers.csv              # Customer dimension data
├── stores.csv                 # Store dimension data
├── riders.csv                 # Rider dimension data
├── experiment_assignment.csv  # Control vs free-delivery assignments
├── orders.csv                 # Raw transaction data (~340,000 rows)
├── questions.md               # Challenge questions
│
├── data/
│   └── processed/             # Cleaned transaction datasets
│
└── outputs/                   # Computed answers and analysis summaries
```

---

## ⚙️ How to Run the Project

### 1. Clone the repository

```bash
git clone https://github.com/ankitan1907/zippto-night-owl.git
cd Zippto-Night-Owl
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the data-cleaning pipeline

```bash
python clean_data.py
```

This generates the cleaned datasets inside `data/processed/`.

### 4. Run the analysis

```bash
python analysis.py
```

This computes the 12 challenge answers and generates the analysis files inside `outputs/`.

### 5. Launch the dashboard

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal to access the interactive dashboard.

**Note:** The `outputs/` directory is pre-computed and committed to this repository so the Streamlit dashboard can run immediately without manually executing the analysis pipeline. If `outputs/` is missing, `app.py` uses verified fallback values from the project analysis.

---

## 🧹 Data Cleaning & Quality Checks

The raw dataset contains duplicates, inconsistent city names, mixed timestamp formats, test orders and refund transactions.

The following cleaning and validation steps were performed:

| Data Quality Check | Result |
|---|---:|
| Raw orders loaded | 340,249 |
| Test rows removed (`is_test=True`) | 917 |
| Duplicate transaction IDs removed after test filtering | 3,685 |
| Final delivered orders | 316,981 |
| Rows with UTC timestamps converted to IST | 102,224 |
| Missing normalized cities | 0 |
| Raw refund rows linked to original delivered orders | 10,128 |
| Unique refund transactions after deduplication | 10,005 |

### City Standardization

City aliases were normalized as follows:

- Mumbai / Bombay → Mumbai
- Bengaluru / Bangalore / BLR → Bengaluru
- Gurgaon / Gurugram → Gurugram
- Hyderabad / Hyd → Hyderabad

### Refund Linking

Refund transactions were linked to their original delivered orders using the `-R` suffix rule.

All 10,128 raw refund rows were successfully matched to their original delivered orders. Duplicate refund transaction IDs were removed, leaving 10,005 unique refund records.

---

## 📊 Methodology & Definitions

### Night Definition

Night orders are delivered orders created between:

**12:00 AM and 3:59 AM IST (hours 0–3).**

### Since Launch

Orders created on or after **28 September 2026, 00:00 IST**.

### Average Order Value (AOV)

Average GMV of delivered orders.

### On-Time Delivery Rate

An order is considered on time when:

```python
delivered_minutes <= promised_minutes
```

**Important:** The night delivery promise is 15 minutes, while the daytime promise is 10 minutes. Therefore, on-time percentages should not be interpreted as a direct comparison of delivery speed.

### Variable Contribution

```text
Variable Contribution =
22% × (GMV − Discount + Refund GMV)
+ Delivery Fee
− Rider Cost
− ₹7 Packaging Cost
```

Refund GMV is negative and reduces contribution.

### Night Store Fixed Cost

```text
Night-enabled stores = 16
Calendar nights = 56
Fixed cost per store per night = ₹2,300

Total Night Fixed Cost =
16 × 56 × ₹2,300

= ₹20,60,800
```

### Break-Even Orders per Store-Night

```text
Break-even Orders =
Fixed Cost per Store-Night
÷ Variable Contribution per Order
```

This calculation assumes variable contribution per order remains constant as order volume increases.

### Rider Cost Assumptions

| Time | Rider Cost per Order |
|---|---:|
| 12 AM–3 AM | ₹58 |
| 4 AM–5 AM | ₹42 |
| 6 AM–9 PM | ₹34 |
| 10 PM–11 PM | ₹42 |

These are hourly rider cost assumptions from the supplied dataset, not petrol or fuel expenses.

---

## 📝 Answers to the 12 Challenge Questions

| Question | Metric | Verified Answer |
|---|---|---|
| Q1 | Total delivered orders | **316,981** |
| Q2 | Net GMV by city since launch | Bengaluru: ₹32,123,771.74; Mumbai: ₹29,164,027.49; Gurugram: ₹17,017,372.66; Hyderabad: ₹16,815,852.52 |
| Q3 | Night share since launch | **16.89%** (29,343 / 173,726) |
| Q4 | Night vs Day AOV | ₹475.08 vs ₹575.30 |
| Q5 | On-time rate (Night vs Day) | 80.31% vs 66.58% (15-min vs 10-min promise) |
| Q6 | Contribution per order (Night vs Day) | −₹24.36 vs +₹94.88 |
| Q7 | Worst city by CM/order | Hyderabad: −₹54.67 (Gurugram has a larger aggregate loss) |
| Q8 | Night repeat rate | **85.72%** (7,687 / 8,968) |
| Q9 | Refund rate (Night vs Day) | 2.72% vs 1.81% |
| Q10 | Duplicate transaction rows removed | 3,685 (after test rows excluded) |
| Q11 | Rows with UTC timestamps | 102,224 |
| Q12 | Free-delivery lift (orders/user) | **+14.85%** (Control: 0.650129; Free delivery: 0.746706) |

---

## 💼 CFO Recommendation

Based on the financial and operational analysis, the recommended approach is to optimize night operations city by city rather than discontinue the service everywhere.

### Bengaluru — Continue & Improve

- Closest to break-even.
- Focus on improving order density, basket size and rider efficiency.
- Monitor contribution per store-night.

### Mumbai — Continue with Targets

- Maintain night operations with explicit break-even targets.
- Improve order density and contribution per order.
- Monitor operational efficiency.

### Hyderabad — Restructure

- Pilot a smaller night-store footprint.
- Evaluate avoidable fixed-cost savings.
- Track customer migration, lost demand and churn.

### Gurugram — Restructure

- Pilot fewer night-enabled stores.
- Monitor order density and store-level profitability.
- Evaluate customer impact before making permanent changes.

### Recommended 8-Week Pilot

| Timeline | Action |
|---|---|
| Weeks 1–2 | Establish store-level contribution baselines and validate avoidable fixed costs. |
| Weeks 1–2 | Review discount usage and investigate refund reasons. |
| Weeks 3–4 | Pilot a smaller night footprint in selected Hyderabad and Gurugram stores. |
| Weeks 3–6 | Test basket-size and order-density improvements in Bengaluru and Mumbai. |
| Weeks 5–8 | Track customer migration, churn, repeat rate and service quality. |
| Week 8 | Make a city/store-level continue, restructure or pause decision. |

**Final Recommendation:** Continue night delivery in Bengaluru and Mumbai with explicit break-even targets. Restructure or pilot a smaller night-store footprint in Hyderabad and Gurugram, then review the results after eight weeks.

---

## ⚠️ Limitations & Assumptions

- **No item-level/menu data:** Product-category profitability cannot be assessed.
- **No GPS, route-distance or traffic data:** The causes of delivery-time differences cannot be established.
- **Rider costs:** These are hourly cost assumptions, not petrol or fuel expenses.
- **Discount analysis:** Discount versus repeat-customer comparisons are observational, not causal.
- **Free-delivery experiment:** The observed +14.85% lift measures order frequency, not proven profitability. Statistical significance has not yet been tested.
- **Break-even assumptions:** The calculation assumes fixed costs are avoidable when a store pauses night service and variable contribution remains constant as order volume changes.
- **Customer migration:** Movement from night to day orders, or complete customer churn, is not fully modelled.
- **City contribution:** City-level total contribution figures are approximate because they use rounded contribution-per-order values.
- **On-time comparison:** Night and day have different promise windows (15 minutes vs 10 minutes). Average night delivery time is 12.51 minutes, compared with 9.12 minutes during the day.

---

## 📦 Original Dataset Notes (v1.1)

The original dataset contains approximately 340,000 order rows across 16 weeks, beginning **3 August 2026**.

### Dataset Description

| File | Description |
|---|---|
| `orders.csv` | Raw order transactions, including promo codes, delivery fees, promised/delivered minutes, refunds and mixed timestamp formats. |
| `customers.csv` | Customer dimension data. |
| `stores.csv` | Store dimension data, including `night_enabled` flags. |
| `riders.csv` | Rider dimension data. |
| `experiment_assignment.csv` | Customer assignments to `free_delivery` or `control` experiment groups. |
| `cost_sheet.json` | Margin, packaging and night-store cost assumptions. |
| `cost_rider_by_hour.csv` | Rider cost assumptions by hour. |
| `questions.md` | The 12 business questions and challenge definitions. |

### Dataset Challenges

The raw data includes:

- Duplicate transaction records.
- Inconsistent city spellings and aliases.
- Mixed UTC and IST timestamps across source systems.
- Test orders.
- Refund transactions represented as negative-value rows.
- Different delivery-cost assumptions across time periods.

These issues were addressed through a reproducible cleaning pipeline before the business analysis was performed.

---

## 🛠️ Technology Stack

- **Python** — Core programming and analysis
- **Pandas** — Data cleaning and transformation
- **NumPy** — Numerical operations
- **Streamlit** — Interactive business intelligence dashboard
- **Plotly** — Interactive charts and visualizations
- **DuckDB** — Analytical SQL and data querying

---

**Project:** Zippto Night Owl — Business Intelligence & Analysis  
**Challenge:** Data Analyst (Gen AI) · India AI Open · Round 2  
**Focus:** Night-delivery profitability, city-level performance, customer behaviour and business recommendations.
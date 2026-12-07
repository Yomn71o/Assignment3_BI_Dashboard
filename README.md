# ☕ Coffee Shop Sales: Executive BI Dashboard

**Assignment 3: Build & Deploy Your Executive BI Dashboard**

An interactive executive dashboard built with Streamlit and Plotly. It analyses **149,116 transactions** (≈ **$698.8K revenue**) from **3 coffee shop locations in New York City** (Astoria, Hell's Kitchen, Lower Manhattan) between **1 Jan and 30 Jun 2023**.


## 🔗 Live Demo

**Streamlit Cloud URL:** `https://<your-app-name>.streamlit.app` ← *replace after deployment*

## 📸 Screenshots

| Overview (KPIs + insights) | Charts |
|---|---|
| ![Overview](screenshots/overview.png) | ![Charts](screenshots/charts.png) |

##  Tech Stack

| Layer | Tool |
|---|---|
| Language | Python 3.10+ |
| Web app / UI | Streamlit |
| Visualisation | Plotly Express |
| Data processing | pandas, NumPy |
| Statistics (OLS trendline) | statsmodels |
| Hosting | Streamlit Community Cloud |

##  Project Structure

```
.
├── app.py                    # Streamlit dashboard
├── data/
│   └── coffee_shop_sales.csv # Dataset (149,116 rows × 11 columns)
├── .streamlit/
│   └── config.toml           # Custom executive theme
├── requirements.txt
├── .gitignore
└── README.md
```

##  Dataset

| Column | Type | Description |
|---|---|---|
| `transaction_id` | int | Unique transaction ID |
| `transaction_date` | date | 2023-01-01 → 2023-06-30 |
| `transaction_time` | time (HH:MM:SS) | Time of sale |
| `transaction_qty` | int | Units sold (1–8) |
| `store_id` | int | Store ID (3, 5, 8) |
| `store_location` | text | Astoria, Hell's Kitchen, Lower Manhattan |
| `product_id` | int | Product ID |
| `unit_price` | float | Price per unit ($0.80 – $45.00) |
| `product_category` | text | 9 categories (Coffee, Tea, Bakery, …) |
| `product_type` | text | 29 product types |
| `product_detail` | text | 80 individual products |

**Calculated fields** (created in `load_data`, using only the columns above):

* `revenue = transaction_qty × unit_price`
* `hour`, `weekday` and `month` (from `transaction_time` / `transaction_date`)

The dataset has no cost column, so the dashboard reports revenue, not profit margin.

## ✨ Features

* **4 sidebar filters:** date range, store location, product category and hour of day. If nothing matches, the app shows a warning and stops.
* **5 KPI cards:** Total Revenue, Transactions, Avg. Ticket, Items Sold and Revenue/Day. Each has a delta against the previous period of the same length. If the data has no such period, the delta compares the 2nd half of the selection with the 1st half. Revenue/Day is also compared with the H1 average.
* **Automated insights:** callouts that change with the filters. They name the top and bottom stores, the leading category and its revenue share, the peak hour, and the best and worst product types. A success or warning box shows month-over-month growth, and a warning appears when one category makes up more than 40% of revenue.
* **Interactive Plotly charts:**
  1. **Trend:** stacked area chart of revenue over time by store (daily, weekly or monthly).
  2. **Comparison:** horizontal grouped bar chart of category revenue by store.
  3. **Drilldown:** treemap from category to product type to product.
  4. **Relationship:** scatter of daily transactions vs. daily revenue with an OLS trendline (statsmodels).
  5. **Heatmap:** revenue by weekday × hour.
* **Data export:** an expander with a preview table and a CSV download of the filtered data.

## 📈 Business Recommendations

All figures below come from the full H1-2023 dataset (all stores, all categories).

1. **Staff and stock for the 7:00–11:00 morning rush, and add an afternoon offer.**
   The four hours from 07:00 to 10:59 bring in **$320K, or 45.8% of all revenue**. At 11:00, hourly revenue drops by about half, from $88.7K to $46.3K, and then stays flat at about $40K per hour until 18:00. The 20:00 hour brings in only **$2.9K (0.4%)**.
   *Action:* Schedule the most baristas and the most pastry stock for 07:00–11:00. Run a 12:00–17:00 "afternoon pick-me-up" bundle to raise that flat period. Check whether staying open in the 20:00 hour is worth its cost.

2. **Sell more whole beans and pastries with brewed drinks.**
   *Coffee beans* have the highest average price ($21.02/unit), but appear in only **1,753 of 149,116 transactions (1.2%)**. Even so, they produce **5.7% of revenue ($40.1K)**. Bakery appears in 22,796 transactions, compared with 103,865 for Coffee and Tea.
   *Action:* Offer a "take the beans home" discount on a bag of the brewed coffee the customer just ordered (for example Ethiopia or Brazilian). Add a breakfast drink + scone/croissant combo for the morning peak. Each extra percentage point of attach rate is high-value revenue.

3. **Raise the average ticket at Astoria to the Lower Manhattan level.**
   Lower Manhattan has the **fewest transactions (47,782)** but the **highest average ticket ($4.81)**. Astoria has more transactions (50,599) but the **lowest ticket ($4.59, 4.7% lower)**. Large drinks are already the best sellers, for example *Sustainably Grown Organic Lg* ($21.2K) and *Dark chocolate Lg* ($21.0K).
   *Action:* Have Astoria staff suggest the large size and an add-on with each order, following Lower Manhattan. Matching Lower Manhattan's ticket on Astoria's traffic would add about **$11K per half-year**. Revenue more than doubled from January ($81.7K) to June ($166.5K, +104%), so plan staffing and supply for H2 on the higher run-rate.

##  Run Locally (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501.

## 👤 Author

Yomna Mostafa · Data Mining · Alexandria University
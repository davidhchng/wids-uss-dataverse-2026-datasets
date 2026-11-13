# Lululime Datathon Dataset

Dataset generator for the WiDS x USS Datathon (November 21, 2026). It simulates four years of sales at Lululime, a fictional athleisure store, and outputs three CSV files for participants.

**Keep this repo private until after the event.** The code and `docs/` describe every hidden pattern in the data.

## Setup

```
pip install -r requirements.txt
cd src
python3 generate.py   # writes data/customers.csv, data/sales.csv, data/items.csv
python3 checks.py     # writes checks/*.png and prints the numbers behind each pattern
cd ..
python3 docs/make_pdf.py   # writes docs/Lululime_Dataset_Plan.pdf
```

`generate.py` takes about 20 seconds and `checks.py` takes about 10 seconds. The seed is fixed, so the output is the same every run.

## Files

| Path | What it is |
|---|---|
| `src/config.py` | Every key date, probability map and effect size. Edit this to tune the dataset. |
| `src/customer.py` | `Customer` class plus `DayPreferences`, `TimePreferences` and `ItemPreferences` |
| `src/generate.py` | Day-by-day simulation that writes the three CSVs |
| `src/checks.py` | One graph per hidden pattern, red herring checks and artifact checks |
| `data/` | Generated CSVs (these are what participants get) |
| `checks/` | Generated verification graphs |
| `docs/make_pdf.py` | Builds the internal dataset plan PDF |
| `docs/Lululime_Dataset_Plan.pdf` | Internal plan: background, hidden patterns, columns and generation approach |

## Output files

**customers.csv**: customer_id, signup_date, age_band, home_area, acquisition_channel, interests, loyalty_join_date

**sales.csv** (one row per item per transaction): transaction_id, date, time, customer_id, item_id, quantity, unit_price_paid, row_type, tier_at_purchase, points_earned, points_redeemed, points_balance_after, notes

**items.csv**: item_id, item_name, category, activity, season, price, production_cost

## How the simulation works

- The store already has a customer base when the simulation starts (Nov 2021). The first year is a warm-up and is dropped from the output.
- New customers arrive every day at random, and every customer has a small daily chance of leaving for good. There is no fixed customer list.
- Each day, every active customer has a chance of visiting. That chance depends on their own traits, the day of the week, the season and whichever events have already happened.
- Customer IDs come from a shuffled pool, so they do not reveal signup order.

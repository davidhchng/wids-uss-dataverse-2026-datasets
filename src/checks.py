# Makes one graph per hidden pattern + red herrings + artifact checks.
# Graphs go into ../checks/. Run after generate.py.
import os
import datetime
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config as cfg

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
OUT = os.path.join(os.path.dirname(__file__), "..", "checks")
os.makedirs(OUT, exist_ok=True)

KEY_DATES = {
    "Competitor": cfg.COMPETITOR_DATE, "Loyalty": cfg.LOYALTY_DATE, "Pilates": cfg.PILATES_START,
    "Repairs": cfg.REPAIR_DATE,
}


def vlines(ax, dates=KEY_DATES, color="grey"):
    for name, d in dates.items():
        ax.axvline(pd.Timestamp(d), color=color, ls="--", lw=1)
        ax.text(pd.Timestamp(d), ax.get_ylim()[1], name, rotation=90, va="top", ha="right", fontsize=8)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=110)
    plt.close(fig)
    print("saved", name)


# ---------------------------------------------------------------
# Load + clean the way a team would
# ---------------------------------------------------------------
sales = pd.read_csv(os.path.join(DATA, "sales.csv"), parse_dates=["date"], keep_default_na=False)
items = pd.read_csv(os.path.join(DATA, "items.csv"))
customers = pd.read_csv(os.path.join(DATA, "customers.csv"), parse_dates=["signup_date"], keep_default_na=False)
customers["loyalty_join_date"] = pd.to_datetime(customers["loyalty_join_date"], errors="coerce")

print("duplicate rows:", sales.duplicated().sum())
sales = sales.drop_duplicates()
for col in ["points_earned", "points_redeemed"]:
    sales[col] = pd.to_numeric(sales[col], errors="coerce").fillna(0)

df = sales.merge(items, on="item_id", how="left")
df["gross"] = df["quantity"] * df["unit_price_paid"]
df["points_dollars"] = df["points_redeemed"] / cfg.POINTS_PER_DOLLAR_OFF
df["net_revenue"] = df["gross"] - df["points_dollars"]
# repair cost counted once, on the drop-off
df["cost_total"] = np.where(df["row_type"] == "Repair Pickup", 0, df["quantity"] * df["production_cost"])
df["profit"] = df["net_revenue"] - df["cost_total"]
df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
df = df.merge(customers, on="customer_id", how="left")

purch = df[df["row_type"] == "Purchase"]
txns = purch.groupby("transaction_id").agg(date=("date", "first"), customer_id=("customer_id", "first"),
                                            gross=("gross", "sum"), net=("net_revenue", "sum"),
                                            points_dollars=("points_dollars", "sum"),
                                            age_band=("age_band", "first"), tier=("tier_at_purchase", "first"))
txns["month"] = txns["date"].dt.to_period("M").dt.to_timestamp()

# ---------------------------------------------------------------
# ARTIFACT CHECKS
# ---------------------------------------------------------------
fig, axes = plt.subplots(2, 2, figsize=(13, 8))
first_visit = df.groupby("customer_id")["date"].min()
new_in_window = customers[customers["signup_date"] >= pd.Timestamp(cfg.DATA_START)]
new_in_window.groupby(new_in_window["signup_date"].dt.to_period("M").dt.to_timestamp()).size().plot(ax=axes[0, 0])
axes[0, 0].set_title("New customers (signups) per month")
vlines(axes[0, 0])

active = df.groupby("month")["customer_id"].nunique()
active.plot(ax=axes[0, 1])
axes[0, 1].set_title("Unique customers per month")
vlines(axes[0, 1])

hours = pd.to_datetime(df["time"], format="%H:%M:%S").dt.hour
hours.value_counts().sort_index().plot(kind="bar", ax=axes[1, 0])
axes[1, 0].set_title("Rows by hour (should be 10-19 only)")

signup_year = customers["signup_date"].dt.year.value_counts().sort_index()
signup_year.plot(kind="bar", ax=axes[1, 1])
axes[1, 1].set_title("customers.csv signup year")
save(fig, "00_artifact_checks.png")

price_check = purch.merge(items[["item_id", "price"]], on="item_id", suffixes=("", "_list"))
odd = price_check[(price_check["unit_price_paid"] != price_check["price"])]
print("rows not at list price:", len(odd), "-> months:", sorted(odd["date"].dt.month.unique()))

# ---------------------------------------------------------------
# P1 seasonality + holiday spike
# ---------------------------------------------------------------
fig, axes = plt.subplots(2, 1, figsize=(13, 8))
season_units = purch.groupby(["month", "season"])["quantity"].sum().unstack()
season_units.plot(ax=axes[0])
axes[0].set_title("P1: units by item season tag per month")
daily = df.groupby("date")["net_revenue"].sum()
daily.plot(ax=axes[1], lw=0.6)
axes[1].set_title("P1: daily net revenue (Black Friday / Boxing Week spikes)")
save(fig, "01_seasonality.png")

# ---------------------------------------------------------------
# P2 day of week + hour
# ---------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(13, 4))
tx_dow = txns.groupby(txns["date"].dt.dayofweek).size() / txns["date"].dt.normalize().groupby(txns["date"].dt.dayofweek).nunique()
tx_dow.plot(kind="bar", ax=axes[0])
axes[0].set_title("P2: avg transactions per day by day of week (0=Mon)")
times = df.drop_duplicates("transaction_id")
times = times.assign(hour=pd.to_datetime(times["time"], format="%H:%M:%S").dt.hour,
                     weekend=times["date"].dt.dayofweek >= 5)
times.groupby(["hour", "weekend"]).size().unstack().plot(ax=axes[1])
axes[1].set_title("P2: transactions by hour, weekday vs weekend")
save(fig, "02_weekly_daily.png")

# ---------------------------------------------------------------
# P3 marathon
# ---------------------------------------------------------------
fig, ax = plt.subplots(figsize=(13, 4))
run_week = purch[purch["activity"] == "Run"].set_index("date")["quantity"].resample("W").sum()
run_week.plot(ax=ax)
for y in range(2023, 2027):
    d = datetime.date(y, 5, 1)
    while d.weekday() != 6:
        d += datetime.timedelta(days=1)
    ax.axvline(pd.Timestamp(d), color="red", ls="--")
ax.set_title("P3: weekly Run units, red = marathon Sunday")
save(fig, "03_marathon.png")
notes = df[df["notes"].str.len() > 0]
print("marathon-ish notes:", notes["notes"].str.contains("marathon|race|half|BMO", case=False).sum())

# ---------------------------------------------------------------
# P4 competitor: leggings share + visits by age band
# ---------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(13, 4))
cat_share = purch.groupby(["month", "category"])["quantity"].sum().unstack()
(cat_share["Leggings"] / cat_share.sum(axis=1)).plot(ax=axes[0])
axes[0].set_title("P4: leggings share of units")
vlines(axes[0], {"Competitor": cfg.COMPETITOR_DATE})
age_tx = txns.groupby(["month", "age_band"]).size().unstack()
base = age_tx[age_tx.index < pd.Timestamp(cfg.COMPETITOR_DATE)].mean()
(age_tx / base).drop(columns=[""], errors="ignore").rolling(3).mean().plot(ax=axes[1])
axes[1].set_title("P4: transactions by age band (indexed to pre-competitor)")
vlines(axes[1], {"Competitor": cfg.COMPETITOR_DATE})
save(fig, "04_competitor.png")

# ---------------------------------------------------------------
# P5 basket composition effect
# ---------------------------------------------------------------
pre_comp = txns[txns["date"] < pd.Timestamp(cfg.COMPETITOR_DATE)]
cust_pre_spend = pre_comp.groupby("customer_id")["gross"].mean()
spend_bucket = pd.qcut(cust_pre_spend, 3, labels=["Low pre-spend", "Mid pre-spend", "High pre-spend"])
t2 = txns.copy()
t2["spend_bucket"] = t2["customer_id"].map(spend_bucket)
t2["period"] = np.where(t2["date"] < pd.Timestamp(cfg.COMPETITOR_DATE), "1 Before competitor",
                        np.where(t2["date"] < pd.Timestamp(cfg.LOYALTY_DATE), "2 Competitor, pre-loyalty",
                                 "3 After loyalty"))
t2 = t2[~((t2["date"].dt.month == 12) | (t2["date"].dt.month == 11))]   # strip holiday months
overall = t2.groupby("period")["gross"].mean()
by_bucket = t2.dropna(subset=["spend_bucket"]).groupby(["period", "spend_bucket"], observed=True)["gross"].mean().unstack()
mix = t2.dropna(subset=["spend_bucket"]).groupby(["period", "spend_bucket"], observed=True).size().unstack()
mix = mix.div(mix.sum(axis=1), axis=0)
print("\nP5 avg basket overall (non-holiday):\n", overall.round(1))
print("P5 avg basket within pre-spend bucket:\n", by_bucket.round(1))
age_basket = t2.groupby(["period", "age_band"])["gross"].mean().unstack().round(1)
print("P5 avg basket by age band:\n", age_basket)
# graph: same months (Jun-Oct) each year so seasonality does not get in the way
t3 = txns[txns["date"].dt.month.isin([6, 7, 8, 9, 10])].copy()
t3["year"] = t3["date"].dt.year
t3 = t3[t3["age_band"] != ""]
yr_all = t3.groupby("year")["gross"].mean().rename("All customers")
yr_age = t3.groupby(["year", "age_band"])["gross"].mean().unstack()
print("P5 Jun-Oct avg basket by year:\n", pd.concat([yr_all, yr_age], axis=1).round(1))
fig, axes = plt.subplots(1, 2, figsize=(14, 4))
yr_age.plot(ax=axes[0], marker="o", alpha=0.6)
yr_all.plot(ax=axes[0], marker="o", color="black", lw=3, legend=True)
axes[0].set_xticks(yr_all.index)
axes[0].set_ylabel("avg basket ($)")
axes[0].set_title("P5: Jun-Oct avg basket, overall (black) vs each age band")
axes[0].legend(loc="center left", bbox_to_anchor=(1, 0.5), fontsize=8)
yr_mix = t3.groupby(["year", "age_band"]).size().unstack()
yr_mix.div(yr_mix.sum(axis=1), axis=0).plot(kind="bar", stacked=True, ax=axes[1])
axes[1].set_title("P5: Jun-Oct transaction mix by age band")
axes[1].legend(loc="center left", bbox_to_anchor=(1, 0.5))
save(fig, "05_composition.png")

# ---------------------------------------------------------------
# P6 loyalty: revenue vs profit, YoY
# ---------------------------------------------------------------
monthly = df.groupby("month").agg(net=("net_revenue", "sum"), profit=("profit", "sum"),
                                  points=("points_dollars", "sum"), gross=("gross", "sum"))
annual = df.assign(fy=np.where(df["date"].dt.month >= 11, df["date"].dt.year + 1, df["date"].dt.year)) \
    .groupby("fy").agg(gross=("gross", "sum"), net=("net_revenue", "sum"), profit=("profit", "sum"),
                       points=("points_dollars", "sum"))
annual["margin"] = annual["profit"] / annual["net"]
print("\nP6 by fiscal year (Nov-Oct):\n", annual.round(0))
fig, ax = plt.subplots(figsize=(13, 4))
monthly[["net", "profit"]].rolling(12).sum().plot(ax=ax)
ax.set_title("P6: trailing 12 month net revenue and profit")
vlines(ax)
save(fig, "06_loyalty_revenue_profit.png")

mem = txns[txns["date"] >= pd.Timestamp(cfg.LOYALTY_DATE)].copy()
mem["member"] = mem["tier"].isin(["Member", "Silver", "Gold"])
print("P6 profit-ish per txn member vs not (gross, points$):")
print(mem.groupby("member")[["gross", "points_dollars", "net"]].mean().round(1))

# ---------------------------------------------------------------
# Rebuild every member's tier from the csv, the way a team would have to.
# Rules: points earned in the last 365 days count (returns take points back). Reaching 600 / 2000 gives
# Silver / Gold from the next visit, for 12 months. Reaching it again while holding the tier restarts the
# 12 months. When a tier runs out it drops to whatever the last 365 days of points are worth.
# ---------------------------------------------------------------
MEMBER_TIERS = ["Member", "Silver", "Gold"]
rank = {"Member": 0, "Silver": 1, "Gold": 2}
TIER_DAYS = pd.Timedelta(days=cfg.TIER_LENGTH_DAYS)
YEAR = pd.Timedelta(days=365)
END = pd.Timestamp(cfg.DATA_END)


def tier_for(points):
    return "Gold" if points >= cfg.GOLD_THRESHOLD else "Silver" if points >= cfg.SILVER_THRESHOLD else "Member"


def rebuild_member(cid, g):
    log, state = [], {"tier": "Member", "expires": None, "since": g["date"].iloc[0]}
    buys, intervals = [], []
    trailing = lambda d: sum(p for dd, p in log if dd >= d - YEAR)

    def change(d, new):
        intervals.append((cid, state["since"], d, state["tier"], new))
        state["tier"], state["since"] = new, d

    def expire_until(d):
        while state["expires"] is not None and d >= state["expires"]:
            e = state["expires"]
            new = tier_for(trailing(e))
            if new != state["tier"]:
                change(e, new)
            state["expires"] = e + TIER_DAYS if new != "Member" else None

    for r in g.itertuples():
        expire_until(r.date)
        before = trailing(r.date)
        log.append((r.date, r.points))
        if r.kind != "Purchase":
            continue
        after = trailing(r.date)
        buys.append((cid, r.date, state["tier"], r.tier_shown, before, after, r.gross))
        new = tier_for(after)
        if new != "Member" and rank[new] >= rank[state["tier"]]:
            if new != state["tier"]:
                change(r.date, new)
            state["expires"] = r.date + TIER_DAYS
    expire_until(END)
    intervals.append((cid, state["since"], END + pd.Timedelta(days=1), state["tier"], None))
    return buys, intervals


mrows = df[df["tier_at_purchase"].isin(MEMBER_TIERS) & df["row_type"].isin(["Purchase", "Return"])]
mev = mrows.groupby("transaction_id").agg(customer_id=("customer_id", "first"), date=("date", "first"),
                                          time=("time", "first"), points=("points_earned", "sum"),
                                          gross=("gross", "sum"), kind=("row_type", "first"),
                                          tier_shown=("tier_at_purchase", "first")).reset_index()
mev = mev.sort_values(["customer_id", "date", "time"])
all_buys, all_iv = [], []
for cid, g in mev.groupby("customer_id", sort=False):
    b, iv = rebuild_member(cid, g)
    all_buys += b
    all_iv += iv
buys = pd.DataFrame(all_buys, columns=["customer_id", "date", "tier", "tier_shown", "before", "after", "gross"])
iv = pd.DataFrame(all_iv, columns=["customer_id", "start", "end", "tier", "next_tier"])
print(f"\ntier rebuild matches tier_at_purchase on {(buys['tier'] == buys['tier_shown']).mean():.1%} of member purchases")

# ---------------------------------------------------------------
# P7 tier gaming: members close to the next tier top up their basket to cross it
# ---------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(13, 4))
after = buys["after"]
axes[0].hist(after[(after > 200) & (after < 2800)], bins=np.arange(200, 2800, 50))
axes[0].axvline(cfg.SILVER_THRESHOLD, color="red")
axes[0].axvline(cfg.GOLD_THRESHOLD, color="red")
axes[0].set_title("P7: trailing-365 points right after each member purchase")
b7 = buys[~buys["date"].dt.month.isin([11, 12])].copy()   # no holiday baskets
b7["progress"] = b7["before"] / b7["tier"].map({"Member": cfg.SILVER_THRESHOLD, "Silver": cfg.GOLD_THRESHOLD})
b7["progress_bucket"] = pd.cut(b7["progress"], [-1, 0.5, 0.75, 1.0], right=False, labels=["0-50%", "50-75%", "75-100%"])
res7 = b7.dropna(subset=["progress_bucket"]).groupby(["tier", "progress_bucket"], observed=True)["gross"].agg(["mean", "size"])
print("P7 avg basket by how close the member was to the next tier (no Nov/Dec):\n", res7.round(1))
res7["mean"].unstack().plot(kind="bar", ax=axes[1])
axes[1].set_title("P7: avg basket by progress to the next tier (no Nov/Dec)")
save(fig, "07_tier_gaming.png")
just_above = ((after >= cfg.SILVER_THRESHOLD) & (after < cfg.SILVER_THRESHOLD + 100)).sum()
just_below = ((after >= cfg.SILVER_THRESHOLD - 100) & (after < cfg.SILVER_THRESHOLD)).sum()
print(f"P7 silver: just below {just_below}, just above {just_above}")
just_above = ((after >= cfg.GOLD_THRESHOLD) & (after < cfg.GOLD_THRESHOLD + 150)).sum()
just_below = ((after >= cfg.GOLD_THRESHOLD - 150) & (after < cfg.GOLD_THRESHOLD)).sum()
print(f"P7 gold: just below {just_below}, just above {just_above}")

# ---------------------------------------------------------------
# P8 demotion -> churn
# Demoted: a Silver tier ran out and dropped to Member on date E.
# Kept: customers holding Silver on the first of each month E who were not demoted that day.
# Compare "came back within 120 days of E", matched on visits in the 180 days before E.
# ---------------------------------------------------------------
txn_dates = df.drop_duplicates("transaction_id")[["customer_id", "date"]]
last_E = END - pd.Timedelta(days=120)
demoted = iv[(iv["tier"] == "Silver") & (iv["next_tier"] == "Member") & (iv["end"] <= last_E)]
demoted = pd.DataFrame({"customer_id": demoted["customer_id"], "E": demoted["end"], "group": "Demoted (Silver->Member)"})
print(f"\nP8 demotions: Silver->Member {len(demoted)}, "
      f"Gold->Silver {((iv['tier'] == 'Gold') & (iv['next_tier'] == 'Silver')).sum()}")
kept = []
for E in pd.date_range(cfg.LOYALTY_DATE, last_E, freq="MS"):
    holding = iv[(iv["tier"] == "Silver") & (iv["start"] < E) & (iv["end"] > E)]
    kept.append(pd.DataFrame({"customer_id": holding["customer_id"], "E": E, "group": "Kept Silver"}))
out8 = pd.concat([demoted] + kept, ignore_index=True)
x = out8.reset_index().merge(txn_dates, on="customer_id", how="left")
x["recent"] = (x["date"] >= x["E"] - pd.Timedelta(days=180)) & (x["date"] < x["E"])
x["back"] = (x["date"] >= x["E"]) & (x["date"] < x["E"] + pd.Timedelta(days=120))
out8 = out8.join(x.groupby("index").agg(recent_visits=("recent", "sum"), came_back=("back", "any")))
out8["recent_bucket"] = pd.cut(out8["recent_visits"], [-1, 1, 3, 1000], labels=["0-1", "2-3", "4+"])
res8 = out8.groupby(["recent_bucket", "group"], observed=True)["came_back"].agg(["mean", "size"]).round(2)
print("P8 came back within 120 days, by visits in prior 180 days:\n", res8)
fig, ax = plt.subplots(figsize=(9, 4))
out8.groupby(["recent_bucket", "group"], observed=True)["came_back"].mean().unstack().plot(kind="bar", ax=ax)
ax.set_title("P8: came back within 120 days (Silver members, demoted vs kept)")
save(fig, "08_demotion.png")

# ---------------------------------------------------------------
# P9 pilates cohort retention
# ---------------------------------------------------------------
first_txn = purch.sort_values(["date", "time"]).groupby("customer_id")["transaction_id"].first()
first_rows = purch[purch["transaction_id"].isin(first_txn.values)]
first_acts = first_rows.groupby("customer_id")["activity"].apply(lambda s: set(s))
c2 = customers.set_index("customer_id")
c2 = c2[(c2["signup_date"] >= pd.Timestamp(cfg.DATA_START)) & (c2["signup_date"] <= pd.Timestamp(datetime.date(2025, 10, 31)))]
c2["first_acts"] = first_acts
c2["group"] = "Other new customers"
c2.loc[(c2["acquisition_channel"] == "Pilates Campaign") & c2["first_acts"].apply(lambda s: s == {"Pilates"} if isinstance(s, set) else False), "group"] = "Pilates campaign: pilates only"
c2.loc[(c2["acquisition_channel"] == "Pilates Campaign") & c2["first_acts"].apply(lambda s: isinstance(s, set) and s != {"Pilates"}), "group"] = "Pilates campaign: + other category"
visits = df.drop_duplicates("transaction_id").groupby("customer_id")["date"].apply(list)
def returned_within(cid, signup, days):
    vs = visits.get(cid, [])
    return any(signup + pd.Timedelta(days=1) <= v <= signup + pd.Timedelta(days=days) for v in vs)
c2["back_180"] = [returned_within(cid, s, 180) for cid, s in zip(c2.index, c2["signup_date"])]
c2["back_365"] = [returned_within(cid, s, 365) for cid, s in zip(c2.index, c2["signup_date"])]
res9 = c2.groupby("group")[["back_180", "back_365"]].mean()
res9["n"] = c2.groupby("group").size()
print("\nP9 came back within 180/365 days:\n", res9.round(2))
fig, ax = plt.subplots(figsize=(8, 4))
res9[["back_180", "back_365"]].plot(kind="bar", ax=ax)
ax.set_title("P9: share of new customers who came back")
save(fig, "09_pilates.png")
new_by_channel = customers[customers["signup_date"] >= pd.Timestamp(cfg.DATA_START)]
print(new_by_channel.groupby([new_by_channel["signup_date"].dt.to_period("Q"), "acquisition_channel"]).size().unstack().fillna(0).tail(8))

# ---------------------------------------------------------------
# P10 + P11 repairs
# ---------------------------------------------------------------
rep = df[df["row_type"].isin(["Repair Drop-off", "Repair Pickup"])].sort_values(["customer_id", "item_id", "date"])
drops = rep[rep["row_type"] == "Repair Drop-off"].drop_duplicates("transaction_id")
picks = rep[rep["row_type"] == "Repair Pickup"].drop_duplicates("transaction_id")
print(f"\nP10 repair drop-offs: {len(drops)}, pickups: {len(picks)}")
# each pickup points at its drop-off through original_transaction_id
m = picks[["transaction_id", "date", "original_transaction_id"]].merge(
    drops[["transaction_id", "date"]].rename(columns={"transaction_id": "original_transaction_id", "date": "drop_date"}),
    on="original_transaction_id")
m["turnaround"] = (m["date"] - m["drop_date"]).dt.days
pick_txn_purchases = purch.groupby("transaction_id")["gross"].sum()
m["bought"] = m["transaction_id"].map(pick_txn_purchases).fillna(0) > 0
m["bucket"] = pd.cut(m["turnaround"], [0, 7, 14, 21, 28, 35, 60])
res11 = m.groupby("bucket", observed=True)["bought"].agg(["mean", "size"])
print("P11 bought something at pickup, by turnaround days:\n", res11.round(2))
fig, axes = plt.subplots(1, 2, figsize=(13, 4))
res11["mean"].plot(kind="bar", ax=axes[0])
axes[0].set_title("P11: % pickups with a purchase, by turnaround days")

# repair users vs outerwear owners who never repaired (owners = bought outerwear in window before repair launch)
owners = purch[(purch["category"] == "Outerwear") & (purch["date"] < pd.Timestamp(cfg.REPAIR_DATE))]["customer_id"].unique()
repairers = drops["customer_id"].unique()
post = df[df["date"] >= pd.Timestamp(cfg.REPAIR_DATE)]
alive = post.groupby("customer_id")["date"].min()   # still around after launch
grp = pd.Series("Owner, never repaired", index=pd.Index(owners, name="customer_id"))
grp[grp.index.isin(repairers)] = "Owner, repaired"
grp = grp[grp.index.isin(alive.index)]
post_p = purch[purch["date"] >= pd.Timestamp(cfg.REPAIR_DATE)]
n_days = (pd.Timestamp(cfg.DATA_END) - pd.Timestamp(cfg.REPAIR_DATE)).days
summary = pd.DataFrame({"group": grp})
summary["outerwear_spend"] = post_p[post_p["category"] == "Outerwear"].groupby("customer_id")["gross"].sum().reindex(summary.index).fillna(0)
summary["other_spend"] = post_p[post_p["category"] != "Outerwear"].groupby("customer_id")["gross"].sum().reindex(summary.index).fillna(0)
summary["visits"] = post.drop_duplicates("transaction_id").groupby("customer_id").size().reindex(summary.index).fillna(0)
summary["still_active_last_6m"] = post.groupby("customer_id")["date"].max().reindex(summary.index) >= pd.Timestamp(cfg.DATA_END) - pd.Timedelta(days=180)
res10 = summary.groupby("group")[["outerwear_spend", "other_spend", "visits", "still_active_last_6m"]].mean()
res10["n"] = summary.groupby("group").size()
print("P10 since repair launch:\n", res10.round(2))
pre = df[df["date"] < pd.Timestamp(cfg.REPAIR_DATE)]
pre_visits = pre[pre["date"] >= pd.Timestamp(cfg.REPAIR_DATE) - pd.Timedelta(days=365)].drop_duplicates("transaction_id").groupby("customer_id").size()
summary["pre_visits"] = pre_visits.reindex(summary.index).fillna(0)
summary["pre_bucket"] = pd.cut(summary["pre_visits"], [-1, 2, 6, 100], labels=["0-2", "3-6", "7+"])
summary["outerwear_share"] = summary["outerwear_spend"] / (summary["outerwear_spend"] + summary["other_spend"]).replace(0, np.nan)
print("P10 matched on visits in the year before launch:\n",
      summary.groupby(["pre_bucket", "group"], observed=True)[["outerwear_share", "visits", "still_active_last_6m"]].mean().round(2))
print(summary.groupby(["pre_bucket", "group"], observed=True).size())
# cannibalization 1: outerwear share of winter-season units (Oct-Mar)
pw = purch.copy()
pw["season_yr"] = np.where(pw["date"].dt.month >= 10, pw["date"].dt.year, pw["date"].dt.year - 1)
pw = pw[pw["date"].dt.month.isin([10, 11, 12, 1, 2, 3]) & (pw["season_yr"] <= 2025)]
g = pw.groupby(["season_yr", "category"])["quantity"].sum().unstack()
ow_share = g["Outerwear"] / g.sum(axis=1)
print("P10 outerwear share of Oct-Mar units:\n", ow_share.round(3))
# cannibalization 2: within the same customers, outerwear units per visit before vs after first repair
first_drop = drops.groupby("customer_id")["date"].min()
vv = df.drop_duplicates("transaction_id")[["customer_id", "date", "transaction_id"]]
vv = vv[vv["customer_id"].isin(first_drop.index) & (vv["date"] >= pd.Timestamp(cfg.REPAIR_DATE) - pd.Timedelta(days=365))]
vv["after_first_repair"] = vv["date"] >= vv["customer_id"].map(first_drop)
vv["outerwear_units"] = vv["transaction_id"].map(purch[purch["category"] == "Outerwear"].groupby("transaction_id")["quantity"].sum()).fillna(0)
print("P10 repair users, outerwear units per visit:\n", vv.groupby("after_first_repair")["outerwear_units"].mean().round(3))
ow_share.plot(kind="bar", ax=axes[1])
axes[1].set_title("P10: outerwear share of Oct-Mar units (repairs launch Apr 2025)")
save(fig, "10_11_repairs.png")

# ---------------------------------------------------------------
# P12 returns vs points share
# ---------------------------------------------------------------
ret = df[df["row_type"] == "Return"]
txns2 = txns.copy()
txns2["points_share"] = txns2["points_dollars"] / txns2["gross"]
# each return points at its purchase through original_transaction_id
returned_txns = ret.loc[ret["original_transaction_id"] != "", "original_transaction_id"].value_counts()
txns2["n_returned"] = txns2.index.map(returned_txns).fillna(0)
txns2["n_units"] = purch.groupby("transaction_id")["quantity"].sum()
txns2["share_bucket"] = pd.cut(txns2["points_share"], [-0.01, 0, 0.25, 0.5, 0.75, 1.0])
res12 = txns2.groupby("share_bucket", observed=True).apply(lambda g: g["n_returned"].sum() / g["n_units"].sum())
print("\nP12 return rate by points share of transaction:\n", res12.round(3))
fig, ax = plt.subplots(figsize=(8, 4))
res12.plot(kind="bar", ax=ax)
ax.set_title("P12: return rate by share of transaction paid with points")
save(fig, "12_returns.png")

# ---------------------------------------------------------------
# RED HERRINGS: same weeks each year
# ---------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(13, 4))
daily_tx = df.drop_duplicates("transaction_id").groupby("date").size()
for ax, (name, d) in zip(axes, [("Website redesign", cfg.WEBSITE_REDESIGN_DATE), ("New manager", cfg.NEW_MANAGER_DATE)]):
    print(f"\n{name}: transactions 28 days after / 28 days before, same calendar date each year")
    for y in range(2023, 2027):
        try:
            dd = pd.Timestamp(datetime.date(y, d.month, d.day))
        except ValueError:
            continue
        before = daily_tx[(daily_tx.index >= dd - pd.Timedelta(days=28)) & (daily_tx.index < dd)]
        after = daily_tx[(daily_tx.index >= dd) & (daily_tx.index < dd + pd.Timedelta(days=28))]
        if len(before) < 28 or len(after) < 28:
            continue
        print(f"  {y}: {after.sum() / before.sum():.3f}" + ("  <- the real event year" if y == d.year else ""))
        win = daily_tx[(daily_tx.index >= dd - pd.Timedelta(days=42)) & (daily_tx.index < dd + pd.Timedelta(days=42))]
        win = win.rolling(7).mean()
        ax.plot((win.index - dd).days, win.values / win.mean(), label=str(y), lw=2.5 if y == d.year else 1)
    ax.axvline(0, color="red")
    ax.legend()
    ax.set_title(f"Red herring: {name} (days from date, indexed)")
save(fig, "13_red_herrings.png")

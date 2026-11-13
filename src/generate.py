# Python libraries
import random
import datetime
import math
import csv
import os

# Set seed for consistency
random.seed(42)

# Local imports
import config as cfg
from customer import Customer, ItemPreferences, ITEMS, ITEMS_BY_ID

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

# Customer ids are drawn from a big shuffled pool so the id says nothing about when someone signed up
CUSTOMER_ID_POOL = random.sample(range(100000, 1000000), 80000)

txn_counter = 0   # temporary transaction key, real ids get assigned after sorting


def weighted_random_choice(distribution_map):
    choices = list(distribution_map.keys())
    weights = list(distribution_map.values())
    return random.choices(choices, weights=weights)[0]


def poisson(lam):
    # Knuth's method, fine for small lambdas
    L = math.exp(-lam)
    k = 0
    p = 1.0
    while True:
        p *= random.random()
        if p <= L:
            return k
        k += 1


def random_days(low, high):
    return datetime.timedelta(days=random.randint(low, high))


# ---------------------------------------------------------------
# Calendar stuff
# ---------------------------------------------------------------
def marathon_date(year):
    # first Sunday of May
    d = datetime.date(year, 5, 1)
    while d.weekday() != 6:
        d += datetime.timedelta(days=1)
    return d


def black_friday(year):
    # US Thanksgiving is the 4th Thursday of November, Black Friday is the day after
    d = datetime.date(year, 11, 1)
    while d.weekday() != 3:
        d += datetime.timedelta(days=1)
    thanksgiving = d + datetime.timedelta(weeks=3)
    return thanksgiving + datetime.timedelta(days=1)


def next_eval_date(date):
    for year in [date.year, date.year + 1]:
        for (m, d) in cfg.TIER_EVAL_DATES:
            eval_date = datetime.date(year, m, d)
            if eval_date > date:
                return eval_date


def build_day_info(date):
    info = {
        "date": date,
        "month": date.month,
        "dow": date.weekday(),
        "is_weekend": date.weekday() >= 5,
        "closed": (date.month == 12 and date.day == 25),
        "discount": 0.0,
        "gift_season": False,
        "extra_items": 0.0,
    }

    # store-wide traffic
    store_factor = cfg.MONTH_FACTOR[date.month]
    bf = black_friday(date.year)
    if bf <= date <= bf + datetime.timedelta(days=2):
        store_factor = cfg.BLACK_FRIDAY_FACTOR
        info["discount"] = cfg.BLACK_FRIDAY_DISCOUNT
        info["gift_season"] = True
        info["extra_items"] = cfg.GIFT_EXTRA_ITEMS
    elif date.month == 12 and date.day <= 24:
        store_factor = 1.1 + cfg.DECEMBER_RAMP * date.day / 24
        info["gift_season"] = True
        info["extra_items"] = cfg.GIFT_EXTRA_ITEMS
    elif date.month == 12 and date.day >= 26:
        store_factor = cfg.BOXING_WEEK_FACTOR
        info["discount"] = cfg.BOXING_WEEK_DISCOUNT
        info["extra_items"] = 0.3
    info["store_factor"] = store_factor

    info["post_competitor"] = date >= cfg.COMPETITOR_DATE
    info["days_since_competitor"] = (date - cfg.COMPETITOR_DATE).days
    info["loyalty_live"] = date >= cfg.LOYALTY_DATE
    info["pilates_campaign"] = cfg.PILATES_START <= date <= cfg.PILATES_END
    info["post_pilates"] = date > cfg.PILATES_END
    info["repair_live"] = date >= cfg.REPAIR_DATE

    race = marathon_date(date.year)
    info["marathon_window"] = race - datetime.timedelta(days=cfg.MARATHON_WINDOW_DAYS) <= date < race

    nxt = next_eval_date(date)
    info["days_to_eval"] = (nxt - date).days if nxt >= cfg.FIRST_TIER_EVAL else 999
    info["is_eval_day"] = (date.month, date.day) in cfg.TIER_EVAL_DATES and date >= cfg.FIRST_TIER_EVAL
    return info


# ---------------------------------------------------------------
# Customers
# ---------------------------------------------------------------
def pick_interests(must_include=None):
    interests = []
    if must_include:
        interests.append(must_include)
    n = random.choice([1, 2, 2])
    while len(interests) < n:
        choice = weighted_random_choice(cfg.INTEREST_MAP)
        if choice not in interests:
            interests.append(choice)
    return interests


def make_customer(signup_date, day_info=None, channel=None):
    age_band = weighted_random_choice(cfg.AGE_BAND_MAP)
    # after the competitor opens, fewer young (price sensitive) people walk in
    if day_info is not None and day_info["post_competitor"] and age_band == "18-24":
        if random.random() < cfg.COMPETITOR_YOUNG_ARRIVAL_DROP:
            age_band = weighted_random_choice(cfg.AGE_BAND_MAP)

    a, b = cfg.PRICE_SENSITIVITY_BETA[age_band]
    if channel is None:
        channel = weighted_random_choice(cfg.ACQUISITION_CHANNEL_MAP)

    customer_args = {
        "customer_id": CUSTOMER_ID_POOL.pop(),
        "signup_date": signup_date,
        "age_band": age_band,
        "home_area": weighted_random_choice(cfg.HOME_AREA_MAP),
        "channel": channel,
        "interests": pick_interests("Pilates" if channel == "Pilates Campaign" else None),
        "visits_per_month": weighted_random_choice(cfg.VISITS_PER_MONTH_MAP),
        "price_sens": random.betavariate(a, b),
        "day_preferences": weighted_random_choice(cfg.DAY_PREFERENCES_MAP),
        "time_preferences": weighted_random_choice(cfg.TIME_PREFERENCES_MAP),
    }
    return Customer(customer_args)


def generate_starting_customers():
    # The store has existed since 2018, so there is already a customer base on SIM_START.
    # Size it so it matches what the arrival + churn rates would settle at.
    customers = []
    for vpm, share in cfg.VISITS_PER_MONTH_MAP.items():
        churn = cfg.DAILY_CHURN_MAP[vpm]
        n = int(cfg.NEW_CUSTOMERS_PER_DAY * share / churn)
        for _ in range(n):
            # how long ago did they sign up? exponential (they survived this long), but not before the store opened
            signup = None
            for _ in range(20):
                days_ago = int(random.expovariate(churn))
                signup = cfg.SIM_START - datetime.timedelta(days=days_ago + 1)
                if signup >= cfg.STORE_OPEN:
                    break
            if signup < cfg.STORE_OPEN:
                signup = cfg.STORE_OPEN + random_days(0, (cfg.SIM_START - cfg.STORE_OPEN).days - 1)
            c = make_customer(signup)
            c.visits_per_month = vpm
            c.base_churn = churn
            c.owns_outerwear = random.random() < 0.05 + 0.35 * (1 - c.price_sens)
            c.owns_leggings = random.random() < 0.5
            customers.append(c)
    return customers


# ---------------------------------------------------------------
# Loyalty helpers
# ---------------------------------------------------------------
TIER_RANK = {"Member": 0, "Silver": 1, "Gold": 2}


def tier_for_points(points):
    if points >= cfg.GOLD_THRESHOLD:
        return "Gold"
    if points >= cfg.SILVER_THRESHOLD:
        return "Silver"
    return "Member"


def gaming_target(c, date, day_info):
    # returns the threshold a member is trying to hit before the next evaluation, or None
    if not c.is_member or day_info["days_to_eval"] > cfg.GAMING_WINDOW_DAYS:
        return None
    trailing = c.trailing_points(date)
    targets = []
    if c.tier == "Gold":
        targets = [cfg.GOLD_THRESHOLD]
    elif c.tier == "Silver":
        targets = [cfg.SILVER_THRESHOLD, cfg.GOLD_THRESHOLD]
    else:
        targets = [cfg.SILVER_THRESHOLD]
    for t in targets:
        if trailing >= t:
            continue
        if trailing >= cfg.GAMING_NEAR_FRACTION * t:
            return t
        return None
    return None


def evaluate_tiers(customers, date):
    for c in customers:
        if not c.is_member:
            continue
        new_tier = tier_for_points(c.trailing_points(date))
        if TIER_RANK[new_tier] < TIER_RANK[c.tier]:
            c.demoted_until = date + datetime.timedelta(days=cfg.DEMOTION_WINDOW_DAYS)
        c.tier = new_tier


# ---------------------------------------------------------------
# Visits
# ---------------------------------------------------------------
def tier_label(c, day_info):
    if not day_info["loyalty_live"]:
        return ""
    if not c.is_member:
        return "Non-member"
    return c.tier


def make_row(txn, date, time, c, item_id, qty, unit_price, row_type, tier, notes=""):
    return {
        "txn": txn, "date": date, "time": time, "customer_id": c.customer_id,
        "item_id": item_id, "quantity": qty, "unit_price_paid": unit_price, "row_type": row_type,
        "tier_at_purchase": tier, "points_earned": 0, "points_redeemed": 0,
        "points_balance_after": "", "notes": notes,
    }


def schedule_repair(c, item_id, date, day_info, pickups):
    days = random.randint(*cfg.REPAIR_FAST_DAYS)
    if date.month in [10, 11, 12, 1, 2] and random.random() < cfg.REPAIR_BACKLOG_PROBABILITY:
        days += random.randint(*cfg.REPAIR_BACKLOG_EXTRA_DAYS)
    pickup_date = date + datetime.timedelta(days=days)
    if pickup_date.month == 12 and pickup_date.day == 25:
        pickup_date += datetime.timedelta(days=1)
    pickups.setdefault(pickup_date, []).append((c, item_id, days))
    c.has_repaired = True


def handle_visit(c, date, day_info, sales_rows, pickups, returns,
                 first_visit=False, repair_only=False, pickup=None):
    global txn_counter
    txn_counter += 1
    txn = txn_counter
    time = c.time_preferences.generate_visit_time(day_info["is_weekend"])
    c.visit_count += 1

    # loyalty sign up
    if day_info["loyalty_live"] and not c.is_member:
        p_join = cfg.LOYALTY_JOIN_PROBABILITY[c.visits_per_month]
        if first_visit:
            p_join = 0.4
        if random.random() < p_join:
            c.is_member = True
            c.loyalty_join_date = date
            c.tier = "Member"
    tier = tier_label(c, day_info)

    rows = []
    item_prefs = ItemPreferences(c)
    first_pilates_visit = first_visit and c.channel == "Pilates Campaign"

    # --- repair pickup (comes first if this visit is a pickup)
    buy_something = True
    if pickup is not None:
        repair_item, turnaround = pickup
        rows.append(make_row(txn, date, time, c, repair_item, 1, 0, "Repair Pickup", tier))
        fast = turnaround <= cfg.REPAIR_SLOW_CUTOFF
        # smooth drop-off around the cutoff instead of a hard step
        fade = 1 / (1 + math.exp((turnaround - cfg.REPAIR_SLOW_CUTOFF) / 2.5))
        cross_sell = cfg.PICKUP_CROSS_SELL_SLOW + (cfg.PICKUP_CROSS_SELL_FAST - cfg.PICKUP_CROSS_SELL_SLOW) * fade
        buy_something = random.random() < cross_sell
        factor = cfg.REPAIR_CHURN_FACTOR_FAST if fast else cfg.REPAIR_CHURN_FACTOR_SLOW
        c.repair_factor = min(c.repair_factor, factor) if c.repair_factor < 1 else factor
        n_items = random.choice([1, 1, 2])
    elif repair_only:
        notes = random.choice(cfg.REPAIR_NOTES)
        rows.append(make_row(txn, date, time, c, "R01", 1, 0, "Repair Drop-off", tier, notes))
        schedule_repair(c, "R01", date, day_info, pickups)
        buy_something = random.random() < 0.2
        n_items = 1
    else:
        n_items = 1 + poisson(c.basket_lambda + day_info["extra_items"])

    basket = {}
    if buy_something:
        basket = item_prefs.generate_items(n_items, day_info, first_pilates_visit)

    # --- repairs instead of buying new (only on normal visits)
    if day_info["repair_live"] and pickup is None and not repair_only:
        for item_id in list(basket.keys()):
            cat = ITEMS_BY_ID[item_id]["category"]
            if cat == "Outerwear" and c.owns_outerwear and random.random() < cfg.REPAIR_INSTEAD_OF_OUTERWEAR:
                del basket[item_id]
                rows.append(make_row(txn, date, time, c, "R01", 1, 0, "Repair Drop-off", tier,
                                     random.choice(cfg.REPAIR_NOTES)))
                schedule_repair(c, "R01", date, day_info, pickups)
                break
        for item_id in list(basket.keys()):
            cat = ITEMS_BY_ID[item_id]["category"]
            if cat == "Leggings" and c.owns_leggings and random.random() < cfg.REPAIR_INSTEAD_OF_LEGGINGS:
                del basket[item_id]
                rows.append(make_row(txn, date, time, c, "R02", 1, 0, "Repair Drop-off", tier,
                                     random.choice(cfg.REPAIR_NOTES)))
                schedule_repair(c, "R02", date, day_info, pickups)
                break

    # --- tier gaming: top up the basket to cross the threshold
    if c.is_member and basket:
        target = gaming_target(c, date, day_info)
        if target is not None and random.random() < cfg.GAMING_TOP_UP_PROBABILITY:
            mult = cfg.TIER_MULTIPLIER[c.tier]
            trailing = c.trailing_points(date)
            for _ in range(4):
                gross = sum(ITEMS_BY_ID[i]["price"] * q for i, q in basket.items()) * (1 - day_info["discount"])
                if trailing + gross * mult >= target:
                    break
                extra = item_prefs.generate_cheap_item(day_info)
                basket[extra] = basket.get(extra, 0) + 1

    # --- pilates campaign customers: did they buy anything outside pilates on visit 1?
    if first_pilates_visit and basket:
        activities = set(ITEMS_BY_ID[i]["activity"] for i in basket)
        c.pilates_only = activities == {"Pilates"}

    # --- notes (only on the first purchase row)
    note = ""
    if basket:
        if day_info["gift_season"] and random.random() < 0.12:
            note = random.choice(cfg.GIFT_NOTES)
        elif day_info["marathon_window"] and any(ITEMS_BY_ID[i]["activity"] == "Run" for i in basket) \
                and random.random() < cfg.MARATHON_NOTE_PROBABILITY:
            note = random.choice(cfg.MARATHON_NOTES)
        elif first_pilates_visit and random.random() < 0.15:
            note = random.choice(cfg.PILATES_NOTES)

    purchase_rows = []
    for item_id, qty in basket.items():
        item = ITEMS_BY_ID[item_id]
        unit_price = round(item["price"] * (1 - day_info["discount"]), 2)
        row = make_row(txn, date, time, c, item_id, qty, unit_price, "Purchase", tier, note)
        note = ""
        purchase_rows.append(row)
        if item["category"] == "Outerwear":
            c.owns_outerwear = True
        if item["category"] == "Leggings":
            c.owns_leggings = True

    # --- points
    if c.is_member and purchase_rows:
        gross = sum(r["unit_price_paid"] * r["quantity"] for r in purchase_rows)
        redeemed = 0
        if c.points_balance >= cfg.REDEEM_UNIT and random.random() < cfg.REDEEM_PROBABILITY:
            max_by_cost = int(gross * cfg.POINTS_PER_DOLLAR_OFF // cfg.REDEEM_UNIT) * cfg.REDEEM_UNIT
            redeemed = min(c.points_balance // cfg.REDEEM_UNIT * cfg.REDEEM_UNIT, max_by_cost)
        earned = int(gross * cfg.POINTS_PER_DOLLAR * cfg.TIER_MULTIPLIER[c.tier])
        c.points_balance = c.points_balance - redeemed + earned
        c.points_log.append((date, earned))

        # split earned/redeemed across rows by price
        earned_left, redeemed_left = earned, redeemed
        for k, r in enumerate(purchase_rows):
            share = r["unit_price_paid"] * r["quantity"] / gross if gross > 0 else 0
            if k == len(purchase_rows) - 1:
                r["points_earned"], r["points_redeemed"] = earned_left, redeemed_left
            else:
                e = int(earned * share)
                rd = int(redeemed * share)
                r["points_earned"], r["points_redeemed"] = e, rd
                earned_left -= e
                redeemed_left -= rd

        points_share = (redeemed / cfg.POINTS_PER_DOLLAR_OFF) / gross if gross > 0 else 0
    else:
        points_share = 0

    rows += purchase_rows
    if c.is_member:
        for r in rows:
            r["points_balance_after"] = c.points_balance

    # --- returns
    ramp = min(1, max(0, (points_share - 0.35) / 0.3))
    return_p = cfg.BASE_RETURN_PROBABILITY + (cfg.POINTS_HEAVY_RETURN_PROBABILITY - cfg.BASE_RETURN_PROBABILITY) * ramp
    for r in purchase_rows:
        for _ in range(r["quantity"]):
            if random.random() < return_p:
                return_date = date + random_days(*cfg.RETURN_DAYS)
                if return_date.month == 12 and return_date.day == 25:
                    return_date += datetime.timedelta(days=1)
                returns.setdefault(return_date, []).append((c, r["item_id"], r["unit_price_paid"]))

    sales_rows.extend(rows)


def handle_return(c, item_id, unit_price, date, day_info, sales_rows):
    global txn_counter
    txn_counter += 1
    time = c.time_preferences.generate_visit_time(day_info["is_weekend"])
    tier = tier_label(c, day_info)
    row = make_row(txn_counter, date, time, c, item_id, -1, unit_price, "Return", tier,
                   random.choice(cfg.RETURN_NOTES))
    if c.is_member:
        row["points_balance_after"] = c.points_balance
    sales_rows.append(row)


# ---------------------------------------------------------------
# Main day loop
# ---------------------------------------------------------------
def visit_probability(c, date, day_info):
    p = c.visits_per_month / 30 * c.day_preferences.scaling_factor(day_info["dow"]) * day_info["store_factor"]
    if day_info["post_competitor"]:
        p *= 1 - cfg.COMPETITOR_VISIT_HIT * c.price_sens ** 2
    if c.is_member:
        p *= cfg.LOYALTY_VISIT_BOOST
    if c.demoted_until is not None and date <= c.demoted_until:
        p *= cfg.DEMOTION_VISIT_FACTOR
    if c.has_repaired:
        p *= cfg.REPAIR_VISIT_BOOST
    if day_info["days_to_eval"] <= cfg.GAMING_WINDOW_DAYS and gaming_target(c, date, day_info) is not None:
        p *= cfg.GAMING_VISIT_BOOST
    return min(p, 0.9)


def simulate():
    print("Generating starting customer base...")
    active = generate_starting_customers()
    all_customers = list(active)
    print(f"Starting customers: {len(active)}")

    sales_rows = []
    pickups = {}
    returns = {}

    current_date = cfg.SIM_START
    while current_date <= cfg.DATA_END:
        day_info = build_day_info(current_date)

        if day_info["is_eval_day"]:
            evaluate_tiers(active, current_date)

        if not day_info["closed"]:
            # scheduled repair pickups and returns (they still happen even if the customer churned)
            for (c, item_id, days) in pickups.pop(current_date, []):
                handle_visit(c, current_date, day_info, sales_rows, pickups, returns, pickup=(item_id, days))
            for (c, item_id, price) in returns.pop(current_date, []):
                handle_return(c, item_id, price, current_date, day_info, sales_rows)

            # regular customers deciding whether to come in
            for c in active:
                if random.random() < visit_probability(c, current_date, day_info):
                    handle_visit(c, current_date, day_info, sales_rows, pickups, returns)
                elif day_info["repair_live"] and c.owns_outerwear and random.random() < cfg.REPAIR_ONLY_VISIT_DAILY:
                    handle_visit(c, current_date, day_info, sales_rows, pickups, returns, repair_only=True)

            # brand new customers
            lam = cfg.NEW_CUSTOMERS_PER_DAY * day_info["store_factor"]
            if day_info["post_competitor"]:
                lam *= 1 - cfg.COMPETITOR_ARRIVAL_DROP
            new_customers = [make_customer(current_date, day_info) for _ in range(poisson(lam))]
            if day_info["pilates_campaign"]:
                extra = poisson(lam * cfg.PILATES_EXTRA_ARRIVALS)
                new_customers += [make_customer(current_date, day_info, channel="Pilates Campaign") for _ in range(extra)]
            for c in new_customers:
                handle_visit(c, current_date, day_info, sales_rows, pickups, returns, first_visit=True)
                active.append(c)
                all_customers.append(c)

        # churn
        for c in active:
            if random.random() < c.churn_probability(current_date, day_info):
                c.active = False
        active = [c for c in active if c.active]

        if current_date.day == 1 and current_date.month == 1:
            print(f"  {current_date}  active customers: {len(active)}  rows so far: {len(sales_rows)}")
        current_date += datetime.timedelta(days=1)

    return all_customers, sales_rows


# ---------------------------------------------------------------
# Writing the csvs
# ---------------------------------------------------------------
def write_items_csv(path):
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["item_id", "item_name", "category", "activity", "season", "price", "production_cost"])
        for item in ITEMS:
            writer.writerow([item["item_id"], item["item_name"], item["category"], item["activity"],
                             item["season"], item["price"], item["cost"]])


def write_sales_csv(sales_rows, path):
    rows = [r for r in sales_rows if r["date"] >= cfg.DATA_START]
    rows.sort(key=lambda r: (r["date"], r["time"], r["txn"]))

    # real transaction ids in time order
    txn_ids = {}
    for r in rows:
        if r["txn"] not in txn_ids:
            txn_ids[r["txn"]] = f"T{1000001 + len(txn_ids)}"

    # a few exact duplicate rows, like a POS that double-posted
    out = []
    for r in rows:
        out.append(r)
        if random.random() < cfg.DUPLICATE_ROW_RATE:
            out.append(r)

    fieldnames = ["transaction_id", "date", "time", "customer_id", "item_id", "quantity", "unit_price_paid",
                  "row_type", "tier_at_purchase", "points_earned", "points_redeemed", "points_balance_after", "notes"]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in out:
            writer.writerow({
                "transaction_id": txn_ids[r["txn"]],
                "date": r["date"].strftime("%Y-%m-%d"),
                "time": r["time"],
                "customer_id": r["customer_id"],
                "item_id": r["item_id"],
                "quantity": r["quantity"],
                "unit_price_paid": r["unit_price_paid"],
                "row_type": r["row_type"],
                "tier_at_purchase": r["tier_at_purchase"],
                "points_earned": r["points_earned"] if r["tier_at_purchase"] not in ["", "Non-member"] else "",
                "points_redeemed": r["points_redeemed"] if r["tier_at_purchase"] not in ["", "Non-member"] else "",
                "points_balance_after": r["points_balance_after"],
                "notes": r["notes"],
            })
    return set(r["customer_id"] for r in rows), len(out)


def write_customers_csv(customers, ids_in_data, path):
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["customer_id", "signup_date", "age_band", "home_area", "acquisition_channel",
                         "interests", "loyalty_join_date"])
        rows = [c for c in customers if c.customer_id in ids_in_data]
        rows.sort(key=lambda c: c.customer_id)   # sorted by id so row order doesn't leak signup order
        for c in rows:
            age = "" if random.random() < cfg.MISSING_AGE_RATE else c.age_band
            area = "" if random.random() < cfg.MISSING_AREA_RATE else c.home_area
            writer.writerow([c.customer_id, c.signup_date.strftime("%Y-%m-%d"), age, area, c.channel,
                             ";".join(c.interests),
                             c.loyalty_join_date.strftime("%Y-%m-%d") if c.loyalty_join_date else ""])
    return len(rows)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    customers, sales_rows = simulate()

    write_items_csv(os.path.join(OUTPUT_DIR, "items.csv"))
    ids_in_data, n_rows = write_sales_csv(sales_rows, os.path.join(OUTPUT_DIR, "sales.csv"))
    n_customers = write_customers_csv(customers, ids_in_data, os.path.join(OUTPUT_DIR, "customers.csv"))
    print(f"sales.csv rows: {n_rows}")
    print(f"customers.csv rows: {n_customers}")
    print("Done!")


if __name__ == "__main__":
    main()

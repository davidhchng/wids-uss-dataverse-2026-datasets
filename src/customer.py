import random
import datetime
from collections import deque

import config as cfg

ITEMS = []
for row in cfg.ITEM_CATALOG:
    ITEMS.append({
        "item_id": row[0], "item_name": row[1], "category": row[2], "activity": row[3],
        "season": row[4], "price": row[5], "cost": row[6], "popularity": row[7],
    })
ITEMS_BY_ID = {item["item_id"]: item for item in ITEMS}
SELLABLE_ITEMS = [item for item in ITEMS if item["category"] != "Repairs"]


class Customer:
    def __init__(self, args):
        self.customer_id = args["customer_id"]
        self.signup_date = args["signup_date"]
        self.age_band = args["age_band"]
        self.home_area = args["home_area"]
        self.channel = args["channel"]
        self.interests = args["interests"]
        self.visits_per_month = args["visits_per_month"]
        self.price_sens = args["price_sens"]
        self.day_preferences = DayPreferences(args["day_preferences"])
        self.time_preferences = TimePreferences(args["time_preferences"])

        self.active = True
        self.base_churn = cfg.DAILY_CHURN_MAP[self.visits_per_month]
        self.basket_lambda = 0.1 + 1.5 * (1 - self.price_sens)   # less price sensitive -> bigger baskets

        # Things that change over time
        self.owns_outerwear = False
        self.owns_leggings = False
        self.is_member = False
        self.loyalty_join_date = None
        self.tier = None
        self.tier_expires = None         # date a Silver/Gold tier runs out (None for plain members)
        self.points_balance = 0
        self.points_log = deque()        # (date, points earned), used for the trailing 365 day total
        self.demoted_until = None
        self.repair_factor = 1.0         # becomes < 1 after their first repair (lower churn)
        self.has_repaired = False
        self.pilates_only = False        # pilates campaign customer who only bought pilates on visit 1
        self.visit_count = 0

    def trailing_points(self, current_date):
        cutoff = current_date - datetime.timedelta(days=365)
        while self.points_log and self.points_log[0][0] < cutoff:
            self.points_log.popleft()
        return sum(p for d, p in self.points_log)

    def churn_probability(self, current_date, day_info):
        p = self.base_churn
        if self.pilates_only:
            p = cfg.PILATES_ONLY_CHURN
        if day_info["post_competitor"]:
            if day_info["days_since_competitor"] < 180:
                p *= 1 + cfg.COMPETITOR_CHURN_BOOST_EARLY * self.price_sens ** 2
            else:
                p *= 1 + cfg.COMPETITOR_CHURN_BOOST_LATER * self.price_sens ** 2
        if self.demoted_until is not None and current_date <= self.demoted_until:
            p *= cfg.DEMOTION_CHURN_BOOST
        p *= self.repair_factor
        return p


class DayPreferences:
    def __init__(self, preferences):
        if preferences not in ["weekday", "weekend", "random"]:
            raise ValueError("Invalid day preference.")
        self.preferences = preferences

    def scaling_factor(self, day):
        is_weekend = day >= 5
        if self.preferences == "weekend" and is_weekend:
            return cfg.WEEKEND_PREFERENCE_FACTOR
        elif self.preferences == "weekend" and not is_weekend:
            return (7 - 2 * cfg.WEEKEND_PREFERENCE_FACTOR) / 5
        elif self.preferences == "weekday" and not is_weekend:
            return cfg.WEEKDAY_PREFERENCE_FACTOR
        elif self.preferences == "weekday" and is_weekend:
            return (7 - 5 * cfg.WEEKDAY_PREFERENCE_FACTOR) / 2
        return 1


class TimePreferences:
    def __init__(self, preferences):
        if preferences not in ["lunch", "after-work", "midday", "random"]:
            raise ValueError("Invalid time preference.")
        self.preferences = preferences

    def generate_visit_time(self, is_weekend):
        minute = random.randint(0, 59)
        second = random.randint(0, 59)

        # weekends are mostly a midday thing no matter what
        if is_weekend:
            hour = int(random.triangular(cfg.OPERATING_HOURS[0], cfg.OPERATING_HOURS[1] + 1, 14))
            hour = min(hour, cfg.OPERATING_HOURS[1])
            return f"{hour:02d}:{minute:02d}:{second:02d}"

        if self.preferences != "random" and random.random() < cfg.TIME_PREFERENCE_FACTOR:
            if self.preferences == "lunch":
                hour = random.randint(*cfg.LUNCH_RANGE)
            elif self.preferences == "after-work":
                hour = random.randint(*cfg.AFTER_WORK_RANGE)
            else:
                hour = random.randint(*cfg.MIDDAY_RANGE)
        else:
            hour = random.randint(*cfg.OPERATING_HOURS)
        return f"{hour:02d}:{minute:02d}:{second:02d}"


class ItemPreferences:
    # Weights for picking items. Built once per customer per day they visit.
    def __init__(self, customer):
        self.customer = customer

    def item_weight(self, item, day_info, first_pilates_visit=False):
        c = self.customer
        w = item["popularity"] * cfg.SEASON_WEIGHT[item["season"]][day_info["month"]]

        if item["activity"] in c.interests:
            w *= cfg.INTEREST_BOOST

        # price sensitive customers lean to cheaper stuff
        w *= (item["price"] / 80) ** (0.4 - 1.2 * c.price_sens)

        if item["activity"] == "Run" and day_info["marathon_window"]:
            w *= cfg.MARATHON_RUN_WEIGHT

        if item["activity"] == "Pilates":
            if day_info["pilates_campaign"]:
                w *= cfg.PILATES_WEIGHT_DURING
            elif day_info["post_pilates"]:
                w *= cfg.PILATES_WEIGHT_AFTER
            if first_pilates_visit:
                w *= cfg.PILATES_FIRST_VISIT_WEIGHT

        if day_info["post_competitor"]:
            if item["category"] == "Leggings":
                w *= 1 - cfg.COMPETITOR_LEGGINGS_HIT_BASE - cfg.COMPETITOR_LEGGINGS_HIT * c.price_sens
            else:
                w *= 1 - 0.1 * c.price_sens
        return w

    def generate_items(self, n, day_info, first_pilates_visit=False):
        weights = [self.item_weight(item, day_info, first_pilates_visit) for item in SELLABLE_ITEMS]
        basket = {}
        for _ in range(n):
            item = random.choices(SELLABLE_ITEMS, weights=weights)[0]
            basket[item["item_id"]] = basket.get(item["item_id"], 0) + 1
        return basket

    def generate_cheap_item(self, day_info):
        # used when someone tops up to hit a tier threshold
        cheap = [item for item in SELLABLE_ITEMS if item["price"] <= 70]
        weights = [self.item_weight(item, day_info) for item in cheap]
        return random.choices(cheap, weights=weights)[0]["item_id"]

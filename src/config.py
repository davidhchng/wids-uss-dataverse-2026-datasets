import datetime

SEED = 42

# ---------------------------------------------------------------
# Key dates
# ---------------------------------------------------------------
STORE_OPEN = datetime.date(2018, 3, 1)       # only used to backdate signup dates of the starting customer base
SIM_START = datetime.date(2021, 11, 1)       # warm-up year starts here (this data gets thrown away)
DATA_START = datetime.date(2022, 11, 1)      # first day that ends up in the csvs
DATA_END = datetime.date(2026, 10, 31)       # last day in the csvs

COMPETITOR_DATE = datetime.date(2024, 3, 15)        # competing store opens across the street
LOYALTY_DATE = datetime.date(2024, 6, 1)            # loyalty program launches
WEBSITE_REDESIGN_DATE = datetime.date(2025, 11, 17) # RED HERRING, nothing in the code uses this (lands right before Black Friday)
PILATES_START = datetime.date(2025, 1, 6)           # pilates marketing push
PILATES_END = datetime.date(2025, 3, 31)
REPAIR_DATE = datetime.date(2025, 4, 1)             # repair program launches
NEW_MANAGER_DATE = datetime.date(2026, 2, 2)        # RED HERRING, nothing in the code uses this

# Store hours (10AM to 8PM every day)
OPERATING_HOURS = (10, 19)   # last hour someone can arrive is 7:xx PM

# ---------------------------------------------------------------
# Customer arrivals and churn
# ---------------------------------------------------------------
NEW_CUSTOMERS_PER_DAY = 6.6               # base rate of brand new customers (before seasonality)
COMPETITOR_ARRIVAL_DROP = 0.10            # fewer new customers walk in once the competitor opens
COMPETITOR_YOUNG_ARRIVAL_DROP = 0.5       # extra drop for 18-24 year olds (they go to the cheaper store)
PILATES_EXTRA_ARRIVALS = 0.9              # pilates push brings in 90% more new customers while it runs

# Visits per month -> share of customers. Also decides how long they stick around.
VISITS_PER_MONTH_MAP = {
    2.0: 0.07,   # regulars
    0.7: 0.23,   # every month or two
    0.2: 0.70,   # a couple times a year
}
DAILY_CHURN_MAP = {   # chance per day that a customer leaves for good, by visits_per_month
    2.0: 1 / 1600,
    0.7: 1 / 1000,
    0.2: 1 / 700,
}

AGE_BAND_MAP = {
    "18-24": 0.25,
    "25-34": 0.35,
    "35-44": 0.22,
    "45-54": 0.12,
    "55+": 0.06,
}
# price sensitivity is hidden from participants, it comes from a beta distribution that depends on age
PRICE_SENSITIVITY_BETA = {
    "18-24": (5, 2),
    "25-34": (3, 3),
    "35-44": (2, 4),
    "45-54": (2, 5),
    "55+": (2, 5),
}

HOME_AREA_MAP = {   # noise column, does nothing
    "Kitsilano": 0.24,
    "Point Grey": 0.18,
    "Fairview": 0.14,
    "Mount Pleasant": 0.12,
    "Downtown": 0.14,
    "Burnaby": 0.08,
    "Richmond": 0.05,
    "Other": 0.05,
}

ACQUISITION_CHANNEL_MAP = {
    "Walk-in": 0.55,
    "Social Media": 0.25,
    "Referral": 0.20,
}

INTEREST_MAP = {
    "Yoga": 0.30,
    "Run": 0.25,
    "Lifestyle": 0.25,
    "Outdoor": 0.15,
    "Pilates": 0.05,
}

# ---------------------------------------------------------------
# When people visit
# ---------------------------------------------------------------
DAY_PREFERENCES_MAP = {
    "weekday": 0.45,
    "weekend": 0.35,
    "random": 0.20,
}
WEEKEND_PREFERENCE_FACTOR = 2.2
WEEKDAY_PREFERENCE_FACTOR = 6 / 5

TIME_PREFERENCES_MAP = {
    "lunch": 0.30,
    "after-work": 0.40,
    "midday": 0.15,
    "random": 0.15,
}
LUNCH_RANGE = (11, 13)
AFTER_WORK_RANGE = (17, 19)
MIDDAY_RANGE = (12, 16)
TIME_PREFERENCE_FACTOR = 0.7

# Store-wide seasonality on visit probability (by month)
MONTH_FACTOR = {
    1: 0.85, 2: 0.75, 3: 0.85, 4: 0.95, 5: 1.05, 6: 1.0,
    7: 0.95, 8: 1.0, 9: 1.12, 10: 0.95, 11: 1.05, 12: 1.35,
}
BLACK_FRIDAY_FACTOR = 2.0        # Fri-Sun after US Thanksgiving
BLACK_FRIDAY_DISCOUNT = 0.25
BOXING_WEEK_FACTOR = 2.2         # Dec 26-31
BOXING_WEEK_DISCOUNT = 0.30
DECEMBER_RAMP = 0.6              # visits ramp up through Dec 1-24, up to +60% by Christmas Eve
GIFT_EXTRA_ITEMS = 0.4           # bigger baskets in the gift season

# ---------------------------------------------------------------
# Competitor (Pattern 4 + the composition effect, Pattern 5)
# ---------------------------------------------------------------
COMPETITOR_VISIT_HIT_BASE = 0.12      # everyone visits a bit less for the first 180 days (trying out the new store), then comes back
COMPETITOR_VISIT_HIT = 0.55           # visits drop by up to 55% more (scaled by price_sens squared, so it hits the young hardest)
COMPETITOR_CHURN_BOOST_EARLY = 4.0    # churn x (1 + this * price_sens^2) for the first 180 days
COMPETITOR_CHURN_BOOST_LATER = 1.0    # after that
COMPETITOR_LEGGINGS_HIT_BASE = 0.1    # leggings are what the competitor undercuts, everyone buys a few less
COMPETITOR_LEGGINGS_HIT = 0.5         # and price sensitive customers buy a lot less

# ---------------------------------------------------------------
# Loyalty (Patterns 6, 7, 8)
# ---------------------------------------------------------------
POINTS_PER_DOLLAR = 1
POINTS_PER_DOLLAR_OFF = 20            # 20 points = $1 off
REDEEM_UNIT = 100                     # points are redeemed in chunks of 100
REDEEM_PROBABILITY = 0.45
TIER_MULTIPLIER = {"Member": 1.0, "Silver": 1.25, "Gold": 1.5}
SILVER_THRESHOLD = 600                # points earned in the last 365 days
GOLD_THRESHOLD = 2000
TIER_LENGTH_DAYS = 365                # reach a threshold -> new tier right away, kept for 12 months
                                      # (reaching it again while you hold the tier restarts the 12 months)
LOYALTY_JOIN_PROBABILITY = {2.0: 0.6, 0.7: 0.4, 0.2: 0.25}   # per visit, by visits_per_month
LOYALTY_VISIT_BOOST = 1.35            # members visit 35% more
GAMING_WINDOW_DAYS = 21               # last 3 weeks before a member's tier runs out
GAMING_NEAR_FRACTION = 0.75           # "near" means within 75%-100% of the threshold
GAMING_VISIT_BOOST = 2.5              # near the threshold with the tier about to run out -> visits more
GAMING_TOP_UP_PROBABILITY = 0.7       # about to lose a tier and near its threshold -> tops up the basket
GAMING_UPGRADE_TOP_UP_PROBABILITY = 0.2   # near the next tier's threshold -> sometimes tops up (no deadline, so less urgent)
DEMOTION_WINDOW_DAYS = 90
DEMOTION_CHURN_BOOST = 6
DEMOTION_VISIT_FACTOR = 0.6

# ---------------------------------------------------------------
# Pilates push (Pattern 9)
# ---------------------------------------------------------------
PILATES_WEIGHT_DURING = 2.0           # everyone buys more pilates stuff during the push
PILATES_WEIGHT_AFTER = 1.4            # and a bit more after it
PILATES_FIRST_VISIT_WEIGHT = 6.0      # pilates campaign customers mostly buy pilates on visit 1
PILATES_ONLY_CHURN = 1 / 90           # pilates-only first basket -> leaves fast

# ---------------------------------------------------------------
# Repairs (Patterns 10, 11)
# ---------------------------------------------------------------
REPAIR_INSTEAD_OF_OUTERWEAR = 0.35    # outerwear owner who was going to buy a jacket repairs instead
REPAIR_INSTEAD_OF_LEGGINGS = 0.12
REPAIR_ONLY_VISIT_DAILY = 1 / 2500    # outerwear owners randomly come in just to drop off a repair
REPAIR_FAST_DAYS = (5, 18)
REPAIR_BACKLOG_PROBABILITY = 0.5      # Oct-Feb the repair shop gets backed up
REPAIR_BACKLOG_EXTRA_DAYS = (8, 30)
REPAIR_SLOW_CUTOFF = 21
PICKUP_CROSS_SELL_FAST = 0.55        # cross-sell chance fades from FAST to SLOW around the 21 day mark
PICKUP_CROSS_SELL_SLOW = 0.12
REPAIR_CHURN_FACTOR_FAST = 0.4        # repair users stick around a lot longer
REPAIR_CHURN_FACTOR_SLOW = 0.75
REPAIR_VISIT_BOOST = 1.15

# ---------------------------------------------------------------
# Marathon (Pattern 3) - first Sunday of May
# ---------------------------------------------------------------
MARATHON_WINDOW_DAYS = 21
MARATHON_RUN_WEIGHT = 2.5
MARATHON_NOTE_PROBABILITY = 0.2

# ---------------------------------------------------------------
# Returns (Pattern 12)
# ---------------------------------------------------------------
BASE_RETURN_PROBABILITY = 0.05
POINTS_HEAVY_RETURN_PROBABILITY = 0.22   # ramps up as points pay for 35% -> 65% of the transaction
RETURN_DAYS = (3, 25)

# ---------------------------------------------------------------
# Messiness
# ---------------------------------------------------------------
DUPLICATE_ROW_RATE = 0.003
MISSING_AGE_RATE = 0.02
MISSING_AREA_RATE = 0.03

# ---------------------------------------------------------------
# Items
# item_id, item_name, category, activity, season, price, cost, popularity
# ---------------------------------------------------------------
ITEM_CATALOG = [
    ("L01", "Flow High-Rise Legging", "Leggings", "Yoga", "All-Season", 98, 36, 1.6),
    ("L02", "Pace Tight 25in", "Leggings", "Run", "All-Season", 118, 44, 1.1),
    ("L03", "Studio Crop Legging", "Leggings", "Pilates", "All-Season", 88, 33, 0.7),
    ("L04", "Everyday Jogger", "Leggings", "Lifestyle", "All-Season", 108, 41, 1.0),
    ("L05", "Trail Hike Pant", "Leggings", "Outdoor", "All-Season", 128, 50, 0.6),
    ("B01", "Flow Bra", "Sports Bras", "Yoga", "All-Season", 58, 20, 1.2),
    ("B02", "Stride Bra", "Sports Bras", "Run", "All-Season", 68, 24, 0.9),
    ("B03", "Core Bra", "Sports Bras", "Pilates", "All-Season", 54, 19, 0.6),
    ("T01", "Breeze Long Sleeve", "Tops", "Run", "All-Season", 78, 28, 0.9),
    ("T02", "Soft Tee", "Tops", "Lifestyle", "All-Season", 58, 19, 1.4),
    ("T03", "Wrap Top", "Tops", "Pilates", "All-Season", 68, 25, 0.5),
    ("T04", "Thermal Half-Zip", "Tops", "Run", "Winter", 108, 42, 0.7),
    ("K01", "Flow Tank", "Tank Tops", "Yoga", "Summer", 48, 16, 1.0),
    ("K02", "Stride Singlet", "Tank Tops", "Run", "Summer", 52, 18, 0.7),
    ("K03", "Ribbed Pilates Tank", "Tank Tops", "Pilates", "Summer", 54, 19, 0.5),
    ("S01", "Pace Short 4in", "Shorts", "Run", "Summer", 64, 23, 0.9),
    ("S02", "Flow Short", "Shorts", "Yoga", "Summer", 58, 21, 0.7),
    ("S03", "Hike Short", "Shorts", "Outdoor", "Summer", 74, 28, 0.5),
    ("S04", "Bike Short", "Shorts", "Pilates", "Summer", 62, 22, 0.5),
    ("O01", "Shell Rain Jacket", "Outerwear", "Outdoor", "Winter", 248, 98, 0.6),
    ("O02", "Down Puffer", "Outerwear", "Outdoor", "Winter", 298, 120, 0.6),
    ("O03", "Run Wind Jacket", "Outerwear", "Run", "All-Season", 168, 64, 0.5),
    ("O04", "Insulated Vest", "Outerwear", "Lifestyle", "Winter", 178, 70, 0.4),
    ("H01", "Cloud Hoodie", "Hoodies & Sweaters", "Lifestyle", "Winter", 128, 47, 1.1),
    ("H02", "Crew Sweatshirt", "Hoodies & Sweaters", "Lifestyle", "Winter", 98, 35, 0.8),
    ("H03", "Fleece Zip-Up", "Hoodies & Sweaters", "Outdoor", "Winter", 148, 56, 0.5),
    ("A01", "Grip Socks", "Accessories", "Pilates", "All-Season", 22, 6, 0.6),
    ("A02", "Run Socks 3-Pack", "Accessories", "Run", "All-Season", 34, 10, 0.8),
    ("A03", "Yoga Mat 5mm", "Accessories", "Yoga", "All-Season", 98, 34, 0.5),
    ("A04", "Water Bottle", "Accessories", "Lifestyle", "All-Season", 38, 11, 0.8),
    ("A05", "Belt Bag", "Accessories", "Lifestyle", "All-Season", 48, 15, 0.9),
    ("A06", "Toque", "Accessories", "Lifestyle", "Winter", 38, 11, 0.6),
    ("A07", "Run Cap", "Accessories", "Run", "Summer", 38, 11, 0.5),
    ("A08", "Gym Duffel", "Accessories", "Lifestyle", "All-Season", 128, 46, 0.3),
    ("A09", "Resistance Band Set", "Accessories", "Pilates", "All-Season", 42, 12, 0.4),
    ("A10", "Pilates Ring", "Accessories", "Pilates", "All-Season", 48, 15, 0.3),
    ("R01", "Repair - Outerwear", "Repairs", "Service", "All-Season", 0, 45, 0),
    ("R02", "Repair - Activewear", "Repairs", "Service", "All-Season", 0, 18, 0),
]

# How much an item's season changes its weight, by month
SEASON_WEIGHT = {
    "Summer": {1: 0.3, 2: 0.4, 3: 0.6, 4: 1.0, 5: 1.6, 6: 2.0, 7: 2.0, 8: 1.7, 9: 0.9, 10: 0.5, 11: 0.4, 12: 0.4},
    "Winter": {1: 1.6, 2: 1.4, 3: 1.0, 4: 0.6, 5: 0.35, 6: 0.25, 7: 0.25, 8: 0.35, 9: 0.8, 10: 1.5, 11: 1.9, 12: 2.0},
    "All-Season": {m: 1.0 for m in range(1, 13)},
}
INTEREST_BOOST = 3.0

# Notes (free text, mostly blank)
GIFT_NOTES = ["gift", "Gift", "gift receipt please", "GIFT", "gift ", "for my sister", "xmas gift"]
MARATHON_NOTES = ["training for the half", "first marathon!", "race day kit", "BMO prep", "marathon in may", "need new shorts for race"]
PILATES_NOTES = ["saw the pilates ad", "reformer class recommended", "pilates ig post", "new to pilates"]
RETURN_NOTES = ["wrong size", "changed mind", "", "", "defect", "size swap", "didnt fit"]
REPAIR_NOTES = ["broken zipper", "torn seam", "zipper", "hole in sleeve", "seam split", "", "delaminating"]

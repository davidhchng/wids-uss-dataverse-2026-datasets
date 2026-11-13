# Builds docs/Lululime_Dataset_Plan.pdf (black Times New Roman, size 12). Run: python3 docs/make_pdf.py
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, ListFlowable, ListItem

import os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Lululime_Dataset_Plan.pdf")
F, FB, FI = "Times-Roman", "Times-Bold", "Times-Italic"

body = ParagraphStyle("body", fontName=F, fontSize=12, leading=15, textColor=colors.black, spaceAfter=8)
h1 = ParagraphStyle("h1", parent=body, fontName=FB, spaceBefore=10, spaceAfter=6, keepWithNext=1)
title = ParagraphStyle("title", parent=body, fontName=FB, alignment=1, spaceAfter=2)
sub = ParagraphStyle("sub", parent=body, alignment=1, spaceAfter=14)
cell = ParagraphStyle("cell", parent=body, spaceAfter=0, leading=14)
cellb = ParagraphStyle("cellb", parent=cell, fontName=FB)

story = []
P = lambda t, s=body: story.append(Paragraph(t, s))
H = lambda t: story.append(Paragraph(t, h1))


def bullets(items, numbered=False):
    lf = ListFlowable(
        [ListItem(Paragraph(t, ParagraphStyle("li", parent=body, spaceAfter=4)), leftIndent=18) for t in items],
        bulletType="1" if numbered else "bullet", start="1" if numbered else None, bulletFormat="%s." if numbered else None,
        bulletFontName=F, bulletFontSize=12, leftIndent=18, bulletColor=colors.black)
    story.append(lf)
    story.append(Spacer(1, 4))


def table(rows, widths):
    data = [[Paragraph(c, cellb if i == 0 else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t)
    story.append(Spacer(1, 10))


P("WiDS x USS Datathon: Dataset Plan", title)
P("Lululime Case, November 2026<br/>Prepared by David Chang", sub)

H("Design Considerations")
bullets([
    "Beginner participants can identify several of the patterns in the data through exploratory analysis alone.",
    "Advanced participants are not able to identify all of the patterns in the data, even with help from AI tools. "
    "This gives the judges a way to separate the top teams from each other.",
    "The patterns tell one connected story about the business, and not a list of separate facts. "
    "The strongest teams will decode that story and propose specific, actionable changes.",
    "Every part of the dataset comes from a random process. New customers arrive throughout the four years, "
    "and existing customers leave over time, which avoids the drop in new customers that was found in last year's dataset.",
    "The dataset contains no machine learning specific features. However, teams are welcome to use modelling if they wish.",
])

H("Background")
P("Note: this section only covers what the dataset needs. The case writers are responsible for the full case text.")
P("Lululime is an athleisure store in Vancouver which sells clothing and accessories for running, yoga, pilates, "
  "outdoor activities and everyday wear. On March 15, 2024, a competing store opened across the street. The competitor "
  "is unnamed in the case and sells similar products at lower prices.")
P("Lululime responded with three initiatives. A loyalty program launched on June 1, 2024, a pilates marketing push ran "
  "from January 6 to March 31, 2025, and a free repair program launched on April 1, 2025. Revenue has since recovered, "
  "and leadership credits the loyalty program. They plan to expand loyalty perks next year and shut down the repair "
  "program, which looks like it only costs money.")
P("The main question for participants is whether leadership should go ahead with this plan. I believe this framing "
  "works well, as the obvious answer is wrong. Teams that look closely at the data will find that the loyalty program "
  "raised revenue but not profit, and that the repair program is the strongest driver of customer retention.")
P("The case asks teams to define and use ARR as revenue from repeat customers over the past 12 months.")

H("Key Dates")
P("These dates must match the case text exactly. Two of them are red herrings, which means they appear in the case "
  "but have no effect in the data.")
table([
    ["Date", "Event", "Effect in the data"],
    ["Nov 1, 2022 to Oct 31, 2026", "Data window (four years)", "N/A"],
    ["Mar 15, 2024", "Competitor opens across the street", "Yes"],
    ["Jun 1, 2024", "Loyalty program launches", "Yes"],
    ["Jan 6 to Mar 31, 2025", "Pilates marketing push", "Yes"],
    ["Apr 1, 2025", "Free repair program launches", "Yes"],
    ["Nov 17, 2025", "Website redesign", "No (red herring)"],
    ["Feb 2, 2026", "New store manager", "No (red herring)"],
], [1.9 * inch, 2.9 * inch, 1.7 * inch])

H("Patterns in the Data")
P("Note: we hope that every team will be able to identify at least three of these patterns. Ideally, no team will "
  "identify all twelve. Teams that find these patterns should receive a higher score in the relevant rubric "
  "categories. Therefore, this list must stay internal.")
P("The patterns are ordered from least difficult to most difficult. The percentages and dollar amounts come from the "
  "verification script and may shift slightly if the configuration changes.")
bullets([
    "<b>Seasonality.</b> Summer items such as shorts and tank tops sell more from May to August, and winter items such "
    "as jackets and hoodies sell more from October to February. Sales ramp up through December, with large spikes "
    "on Black Friday weekend and during Boxing Week.",
    "<b>Weekly and daily rhythm.</b> Weekends are busier than weekdays. On weekdays, visits peak at lunch and after work.",
    "<b>Marathon spike.</b> Running gear sells much more in the three weeks before the Vancouver marathon (the first "
    "Sunday of May) every year. The notes column contains hints such as \"training for the half\".",
    "<b>The competitor hits one category and one segment.</b> The leggings share of units drops from about 19% to about "
    "15%, as the competitor undercuts leggings. Customers aged 18 to 24 drop to about 55% of their previous visits, "
    "while older customers are barely affected.",
    "<b>The average basket rises after the competitor opens, but this is a composition effect.</b> From June to October, "
    "the average basket goes from about $149 in 2023 to about $156 in 2024. However, the average within each age band "
    "stays flat. The young, lower-spending customers left, which pushes the overall average up. Teams that credit the "
    "loyalty program for the larger basket are incorrect.",
    "<b>Loyalty raises revenue, but not profit.</b> Members visit more often, and net revenue in the final year is about "
    "6% above the first year. However, once redeemed points are counted as a cost, profit stays flat and the profit "
    "margin falls from about 63% to about 59%.",
    "<b>Tier gaming.</b> When teams rebuild each member's points over the past 365 days at each evaluation date, the "
    "totals pile up just above the Silver (600) and Gold (2,000) thresholds. Members near a threshold make extra "
    "purchases in the three weeks before an evaluation.",
    "<b>Demotion causes churn.</b> Silver members who drop to Member at an evaluation rarely come back. Only about 6% "
    "return within 120 days, compared to about 30% of members who kept Silver with similar activity.",
    "<b>Most pilates campaign customers do not return.</b> Campaign customers who only bought pilates items on their "
    "first visit return about 45% of the time, compared to about 80% for campaign customers who also bought from "
    "another category.",
    "<b>Repairs cannibalize jacket sales, but repair users stay the longest.</b> The outerwear share of winter units "
    "falls from about 10.8% to about 8.3%, and repair users buy about 40% fewer jackets per visit after their first "
    "repair. However, repair users have the lowest churn of any group. Repair users are partly a self-selected group, "
    "so the strongest teams will compare them against customers with similar activity before the program launched.",
    "<b>Repair turnaround matters.</b> When a repair takes under three weeks, about half of customers buy something "
    "when they pick it up. When it takes longer, this falls to about 10% to 20%. Repairs slow down from October to "
    "February due to a backlog.",
    "<b>Points-heavy purchases get returned more.</b> The return rate is about 5% for regular purchases, but rises to "
    "about 20% when points pay for more than half of the transaction.",
], numbered=True)

H("Red Herrings")
P("The website redesign (November 17, 2025) and the new store manager (February 2, 2026) have no effect in the "
  "generator code. Both dates are placed next to real seasonal changes so that they look tempting. The website "
  "redesign falls right before Black Friday, and the new manager starts during the February slump. Teams that only "
  "compare before and after each date may think these events mattered. Teams that compare the same weeks in other "
  "years will see the same change every year.")
P("A red herring must never share a time window with a real effect. The website redesign was first planned for "
  "September 2024. However, that date fell in the three weeks before the first tier evaluation, which has a real "
  "increase in visits, so it was moved.")

H("Dataset Overview")
P("The dataset consists of three .csv files. Teams will need to join them using customer_id and item_id.")
P("<b>customers.csv</b> contains one row per customer:")
table([
    ["Column", "Description"],
    ["customer_id", "A unique, anonymous number for each customer."],
    ["signup_date", "The date of the customer's first purchase. Some customers signed up before the data window."],
    ["age_band", "One of 18-24, 25-34, 35-44, 45-54 or 55+. A small number of values are blank."],
    ["home_area", "The customer's neighbourhood. This column has no effect on behaviour."],
    ["acquisition_channel", "One of Walk-in, Social Media, Referral or Pilates Campaign."],
    ["interests", "One or two activities, separated by a semicolon (such as Run;Yoga)."],
    ["loyalty_join_date", "The date the customer joined the loyalty program. Blank if they never joined."],
], [1.8 * inch, 4.7 * inch])
P("<b>sales.csv</b> contains one row per item per transaction. A transaction with three items appears as three rows.")
table([
    ["Column", "Description"],
    ["transaction_id", "A unique ID for each transaction, in time order."],
    ["date, time", "When the transaction happened. The store is open 10 AM to 8 PM every day except December 25."],
    ["customer_id", "Join key to customers.csv."],
    ["item_id", "Join key to items.csv."],
    ["quantity", "Number of units. Returns use -1."],
    ["unit_price_paid", "Price per unit. This is lower than the list price during Black Friday weekend (25% off) "
                        "and Boxing Week (30% off)."],
    ["row_type", "One of Purchase, Return, Repair Drop-off or Repair Pickup."],
    ["tier_at_purchase", "Blank before the loyalty program, then Non-member, Member, Silver or Gold."],
    ["points_earned, points_redeemed", "Points for this row. Blank for non-members."],
    ["points_balance_after", "The member's balance after the transaction."],
    ["notes", "Free text, mostly blank. Includes gift notes, return reasons, repair details and marathon hints."],
], [1.8 * inch, 4.7 * inch])
P("<b>items.csv</b> contains one row per product (38 items):")
table([
    ["Column", "Description"],
    ["item_id, item_name", "Unique ID and product name."],
    ["category", "Leggings, Sports Bras, Tops, Tank Tops, Shorts, Outerwear, Hoodies &amp; Sweaters, "
                 "Accessories or Repairs."],
    ["activity", "Run, Yoga, Pilates, Outdoor, Lifestyle or Service (for repairs)."],
    ["season", "Summer, Winter or All-Season."],
    ["price", "List price before any discount. Repairs have a price of $0."],
    ["production_cost", "Cost to the store for one unit. For repairs, this is the cost per repair, which should "
                        "be counted once on the drop-off row."],
], [1.8 * inch, 4.7 * inch])
P("The dataset also includes some intentional messiness for the data cleaning portion of the rubric. About 0.3% of "
  "sales rows are exact duplicates, the notes column has inconsistent capitalization, and a few age_band and "
  "home_area values are blank.")

H("Loyalty Rules for the Case Text")
bullets([
    "Members earn 1 point per dollar spent. Silver members earn 1.25 points per dollar, and Gold members earn 1.5.",
    "20 points are worth $1 off, and points are redeemed in groups of 100.",
    "Tiers are based on points earned in the past 365 days. Silver requires 600 points and Gold requires 2,000 points.",
    "Tiers are evaluated on January 1, April 1, July 1 and October 1. The first evaluation is on October 1, 2024.",
])

H("How the Dataset Is Generated")
P("The generator follows the same structure as last year's code. The config.py file holds every date and effect "
  "size, customer.py holds the Customer class and preference classes, and generate.py runs the simulation one day "
  "at a time.")
bullets([
    "The simulation starts on November 1, 2021 with an existing customer base, which matches a store that has been "
    "open since 2018. The first year is a warm-up and is removed from the output.",
    "Each day, new customers arrive at random. The number of arrivals goes up during the holidays and the pilates "
    "push, and goes down after the competitor opens.",
    "Each customer has hidden traits, such as price sensitivity, visit frequency and preferred days and times. "
    "Price sensitivity depends on age, and it controls how strongly the competitor affects each customer.",
    "Each day, every active customer has a chance of visiting. This chance depends on their traits, the season, the "
    "day of the week and which events have already happened.",
    "Each customer also has a small daily chance of leaving for good. This chance rises after a tier demotion and falls "
    "after a repair.",
    "Some patterns are not coded directly. For example, the basket composition effect (pattern 5) comes from "
    "price-sensitive customers leaving after the competitor opens.",
])

H("How the Patterns Are Verified")
P("The checks.py script produces one graph for each pattern, as well as graphs that check for unintended artifacts. "
  "These include new customers per month, unique customers per month, transactions by hour and signup years. For "
  "the red herrings, the script compares the four weeks before and after each date against the same weeks in every "
  "other year.")
P("Before the event, I would like to test the dataset on someone who has not seen this document. If they find more "
  "than five patterns within a few hours, the harder patterns should be made more subtle.")

H("Assumptions")
P("The design of this dataset implies some assumptions, which should be stated in the case:")
bullets([
    "List prices and production costs stay the same for the full four years.",
    "There are no promotions other than Black Friday weekend, Boxing Week and the loyalty program.",
    "The store is open 10 AM to 8 PM every day except December 25.",
    "All transactions happen in store. There is no online channel.",
])

doc = SimpleDocTemplate(OUT, pagesize=letter, leftMargin=inch, rightMargin=inch, topMargin=inch, bottomMargin=inch,
                        title="WiDS x USS Datathon: Dataset Plan (Lululime)", author="David Chang")


def footer(canvas, doc):
    canvas.setFont(F, 12)
    canvas.setFillColor(colors.black)
    canvas.drawCentredString(letter[0] / 2, 0.6 * inch, str(doc.page))


doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("ok")

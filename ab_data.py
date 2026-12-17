"""Practice data of the AI Data Analyst internship, Level 2 (CareerByteCode). Plain Python 3, nothing to install.
Every set (1-20) is the same small business as Level 1, now selling on its website. It ran an A/B test for 14 days:
half of the visitors saw the old product page (A), half saw a new one (B). Your job: decide, with numbers, if B should ship.
The rows are made from the set number, so you, your trainer and Colab always get exactly the same data."""
import csv
import os
import random

SHOPS = [("Anna Bakery", "Chennai", "bakery"), ("Kumar Mobiles", "Madurai", "phone shop"), ("Green Leaf Cafe", "Bengaluru", "cafe"),
         ("Sri Textiles", "Coimbatore", "clothes shop"), ("Book Nook", "Pune", "book shop"), ("Fresh Mart", "Hyderabad", "grocery"),
         ("Spark Electricals", "Kochi", "electrical shop"), ("Glow Salon", "Mumbai", "salon"), ("Fit Zone", "Delhi", "gym"),
         ("Paws Pet Store", "Jaipur", "pet shop"), ("Toy Planet", "Lucknow", "toy shop"), ("Sweet Spot", "Kolkata", "sweet shop"),
         ("Print Hub", "Ahmedabad", "print shop"), ("Cycle World", "Mysuru", "cycle shop"), ("Herbal Care", "Trichy", "pharmacy"),
         ("Pizza Corner", "Chandigarh", "pizza shop"), ("Shoe Box", "Indore", "shoe shop"), ("Craft Studio", "Goa", "art shop"),
         ("Tech Fix", "Vizag", "laptop repair"), ("Flower Bay", "Puducherry", "florist")]
COLS = ["session_id", "day", "user_id", "variant", "device", "source", "pages", "seconds", "added_cart", "bought", "revenue", "returned"]
DAYS = 14


def shop(s):
    s = max(1, min(20, int(s)))
    n, c, k = SHOPS[s - 1]
    r = random.Random(7300 + s)
    return {"set": s, "biz": n, "city": c, "kind": k, "price": r.choice([249, 399, 549, 799]),
            "base": {"mobile": r.choice([0.030, 0.034, 0.038]), "desktop": r.choice([0.050, 0.056, 0.062])},
            "lift": {"mobile": r.choice([0.22, 0.28, 0.35]), "desktop": r.choice([-0.06, -0.03, 0.0])}}


def raw_rows(s):
    """The sessions as the website logged them, with 3 problems to clean on Day 2: copied rows, bots, people in both groups."""
    A = shop(s); r = random.Random(9100 + A["set"])
    rows, sid = [], 50000 * A["set"]
    users = [f"U{A['set']:02d}{i:05d}" for i in range(1, 12001)]
    for i, u in enumerate(users):
        variant = "A" if r.random() < 0.5 else "B"
        device = "mobile" if r.random() < 0.64 else "desktop"
        for _ in range(1 + (r.random() < 0.25)):
            sid += 1
            src = r.choices(["ads", "organic", "whatsapp"], [0.45, 0.35, 0.20])[0]
            p = A["base"][device] * (1 + (A["lift"][device] if variant == "B" else 0)) * (1.25 if src == "whatsapp" else 1)
            bought = r.random() < p
            cart = bought or r.random() < p * 2.2
            qty = 1 + (r.random() < 0.3)
            rows.append({"session_id": f"S{sid}", "day": 1 + r.randrange(DAYS), "user_id": u, "variant": variant, "device": device, "source": src,
                         "pages": 1 + int(r.expovariate(0.35)) + 2 * cart, "seconds": 8 + int(r.expovariate(1 / 70)) + 60 * cart,
                         "added_cart": int(cart), "bought": int(bought), "revenue": A["price"] * qty if bought else 0,
                         "returned": int(bought and r.random() < (0.07 if variant == "B" and device == "desktop" else 0.05))})
    for _ in range(60):                                   # bots: very many pages in almost no time, never buy
        sid += 1
        rows.append({"session_id": f"S{sid}", "day": 1 + r.randrange(DAYS), "user_id": f"BOT{r.randrange(999):03d}", "variant": r.choice("AB"),
                     "device": "desktop", "source": "organic", "pages": 60 + r.randrange(140), "seconds": r.randrange(3),
                     "added_cart": 0, "bought": 0, "revenue": 0, "returned": 0})
    both = r.sample(users[:2000], 45)                     # a bug showed some people both pages: their numbers mean nothing
    for u in both:
        mine = [x for x in rows if x["user_id"] == u]
        sid += 1
        rows.append(dict(mine[0], session_id=f"S{sid}", variant="B" if mine[0]["variant"] == "A" else "A", day=min(DAYS, mine[0]["day"] + 1)))
    for x in r.sample(rows, 70):                          # the logger wrote some rows twice
        rows.append(dict(x))
    r.shuffle(rows)
    return rows


def write(s, folder="data"):
    """Saves data/sessions.csv once. Safe to call every day."""
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, "sessions.csv")
    if not os.path.exists(p):
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
            w.writeheader(); w.writerows(raw_rows(s))
    return p

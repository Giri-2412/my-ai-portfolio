"""Create data/products.csv with 80 synthetic products (no real data)."""
import os
import random

import pandas as pd

random.seed(44)
N_ROWS = 80

CATALOG = {
    "Backpack": {
        "brands": ["TrailNest", "Kavya Gear", "UrbanPack"],
        "materials": ["Polyester", "Nylon", "Canvas"],
        "colors": ["Black", "Navy Blue", "Olive Green", "Grey"],
        "sizes": ["20 L", "25 L", "30 L", "35 L"],
        "features": ["padded shoulder straps", "laptop sleeve", "water resistant fabric",
                     "two side pockets", "front zip pocket", "adjustable chest strap"],
        "price": (799, 3499),
    },
    "Water Bottle": {
        "brands": ["AquaLeaf", "SipWell", "HydroMate"],
        "materials": ["Stainless Steel", "Glass", "BPA-free Plastic"],
        "colors": ["Silver", "Teal", "Matte Black", "Coral"],
        "sizes": ["500 ml", "750 ml", "1 L"],
        "features": ["leak-proof lid", "wide mouth", "carry loop", "double wall insulation",
                     "easy to clean", "dishwasher safe"],
        "price": (299, 1499),
    },
    "Kurta": {
        "brands": ["Rangoli Threads", "Nila Weaves", "Kesar Lane"],
        "materials": ["Cotton", "Linen", "Rayon"],
        "colors": ["Maroon", "Mustard", "Indigo", "White"],
        "sizes": ["S", "M", "L", "XL"],
        "features": ["mandarin collar", "three-quarter sleeves", "straight fit",
                     "side slits", "machine washable", "block print"],
        "price": (599, 2499),
    },
    "Headphones": {
        "brands": ["SoundArc", "BeatNova", "Tunify"],
        "materials": ["ABS Plastic", "Memory Foam", "Aluminium"],
        "colors": ["Black", "White", "Blue", "Red"],
        "sizes": ["Over-ear", "On-ear", "In-ear"],
        "features": ["bluetooth connectivity", "built-in microphone", "foldable design",
                     "usb-c charging", "soft ear cushions", "volume controls"],
        "price": (999, 5999),
    },
    "Cookware": {
        "brands": ["KitchenKraft", "Annapurna Home", "CookEase"],
        "materials": ["Aluminium", "Cast Iron", "Tri-ply Stainless Steel"],
        "colors": ["Black", "Silver", "Red"],
        "sizes": ["20 cm", "24 cm", "28 cm"],
        "features": ["non-stick coating", "heat-resistant handle", "induction base",
                     "glass lid", "even heat spread", "pouring rim"],
        "price": (699, 3999),
    },
    "Desk Lamp": {
        "brands": ["LumiDesk", "BrightBay", "GlowForm"],
        "materials": ["Plastic", "Metal", "Bamboo"],
        "colors": ["White", "Black", "Wood Brown"],
        "sizes": ["35 cm height", "45 cm height", "50 cm height"],
        "features": ["adjustable arm", "touch dimmer", "three colour modes",
                     "usb power", "flicker-free light", "compact base"],
        "price": (499, 2799),
    },
}


def make_row(i, category):
    c = CATALOG[category]
    lo, hi = c["price"]
    return {
        "product_id": f"P{i + 1:03d}",
        "category": category,
        "brand": random.choice(c["brands"]),
        "material": random.choice(c["materials"]),
        "color": random.choice(c["colors"]),
        "size": random.choice(c["sizes"]),
        "price": str(random.randrange(lo, hi, 50) + 49),
        "features": "; ".join(random.sample(c["features"], random.randint(3, 4))),
    }


def main():
    cats = list(CATALOG)
    rows = [make_row(i, cats[i % len(cats)]) for i in range(N_ROWS)]

    # Edge case: very long brand name (50+ characters) -> P015
    rows[14]["brand"] = "Sri Venkateswara Heritage Handloom and Lifestyle Products Private Limited"

    # Edge case: only 2 attributes filled (category + brand) -> P021 and P056
    for idx, brand in ((20, "Nila Weaves"), (55, "SoundArc")):
        keep = {"product_id": rows[idx]["product_id"], "category": rows[idx]["category"], "brand": brand}
        rows[idx] = {k: keep.get(k, "") for k in rows[idx]}

    # Rows with exactly one missing attribute
    rows[5]["color"] = ""      # P006
    rows[30]["size"] = ""      # P031
    rows[45]["material"] = ""  # P046
    rows[70]["features"] = ""  # P071
    rows[33]["price"] = ""     # P034

    df = pd.DataFrame(rows)
    os.makedirs("data", exist_ok=True)
    df.to_csv("data/products.csv", index=False, encoding="utf-8")
    print(f"Wrote data/products.csv with {len(df)} rows")


if __name__ == "__main__":
    main()

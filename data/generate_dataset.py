"""Generate and clean the restaurant simulation with pandas and NumPy."""

from collections import Counter
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd


SEED = 61143
DATES = pd.date_range("2026-10-01", periods=28)
DATA_DIR = Path(__file__).resolve().parent

BRANCHES = [
    ("CBG-01", "Cabang Pusat", "Padang", -0.9518, 100.3638, 10, 27),
    ("CBG-02", "Cabang Pesisir", "Padang", -0.9702, 100.3443, 8, 22),
    ("CBG-03", "Cabang Utara", "Padang", -0.8938, 100.3506, 8, 20),
]

# Unit purchase costs are in IDR per gram and stay fixed during the simulation.
INGREDIENTS = [
    ("BHN-01", "Beras", "Bahan pokok", 16),
    ("BHN-02", "Ayam", "Protein", 42),
    ("BHN-03", "Daging sapi", "Protein", 144),
    ("BHN-04", "Ikan", "Protein", 61),
    ("BHN-05", "Tempe", "Protein", 22),
    ("BHN-06", "Cabai", "Bumbu", 68),
    ("BHN-07", "Santan", "Dairy dan santan", 33),
    ("BHN-08", "Sayuran", "Sayur dan buah", 27),
    ("BHN-09", "Tepung", "Bahan pokok", 15),
    ("BHN-10", "Minyak", "Bahan pokok", 23),
    ("BHN-11", "Teh", "Minuman", 100),
    ("BHN-12", "Jeruk", "Sayur dan buah", 25),
    ("BHN-13", "Gula", "Bahan pokok", 17),
    ("BHN-14", "Kopi", "Minuman", 190),
    ("BHN-15", "Pisang", "Sayur dan buah", 19),
    ("BHN-16", "Bubuk agar", "Bahan pokok", 160),
]

# Recipe entries map ingredient numbers to grams per portion.
MENUS = [
    ("MNU-01", "Nasi Ayam Lado Hijau", "Makanan utama", "Goreng", 29000, 12,
     {1: 90, 2: 160, 6: 22, 8: 45, 10: 14}),
    ("MNU-02", "Nasi Rendang Sapi", "Makanan utama", "Gulai", 34000, 15,
     {1: 90, 3: 155, 6: 22, 7: 55, 8: 35, 10: 12}),
    ("MNU-03", "Nasi Ikan Bakar", "Makanan utama", "Bakar", 36000, 18,
     {1: 90, 4: 190, 6: 22, 8: 45, 10: 11}),
    ("MNU-04", "Nasi Gulai Ayam", "Makanan utama", "Gulai", 30000, 13,
     {1: 90, 2: 155, 6: 21, 7: 65, 8: 40}),
    ("MNU-05", "Nasi Tempe Balado", "Makanan utama", "Goreng", 23000, 10,
     {1: 90, 5: 120, 6: 26, 8: 50, 10: 16}),
    ("MNU-06", "Tempe Mendoan", "Camilan", "Goreng", 15000, 8,
     {5: 100, 6: 10, 9: 40, 10: 18}),
    ("MNU-07", "Bakwan Sayur", "Camilan", "Goreng", 14000, 8,
     {8: 85, 9: 50, 10: 16}),
    ("MNU-08", "Es Teh Manis", "Minuman", "Bar", 8000, 5,
     {11: 5, 13: 20}),
    ("MNU-09", "Es Jeruk Peras", "Minuman", "Bar", 12000, 6,
     {12: 190, 13: 14}),
    ("MNU-10", "Kopi Seduh", "Minuman", "Bar", 14000, 7,
     {14: 16, 13: 8}),
    ("MNU-11", "Pisang Goreng", "Pencuci mulut", "Goreng", 16000, 9,
     {15: 150, 9: 40, 10: 16, 13: 10}),
    ("MNU-12", "Puding Santan", "Pencuci mulut", "Bar", 15000, 5,
     {7: 105, 13: 26, 16: 10}),
]

NEGATIVE_REVIEWS = [
    ("Pesanan datang jauh lebih lama dari perkiraan.", "Waktu tunggu"),
    ("Waktu tunggunya terasa lama saat jam makan.", "Waktu tunggu"),
    ("Kami menunggu cukup lama sebelum makanan siap.", "Waktu tunggu"),
    ("Minuman sudah datang, makanan menyusul cukup lama.", "Waktu tunggu"),
    ("Makanan tiba agak dingin.", "Suhu makanan"),
    ("Salah satu lauk sudah tidak hangat saat disajikan.", "Suhu makanan"),
    ("Rasa sambalnya terlalu asin buat saya.", "Rasa"),
    ("Pesanan dibawa pulang dan kuahnya sedikit tumpah.", "Kemasan"),
]

POSITIVE_REVIEWS = [
    ("Ayamnya empuk dan bumbunya terasa.", "Rasa"),
    ("Sambal hijaunya segar dan cocok dengan lauk.", "Rasa"),
    ("Porsinya pas untuk makan siang.", "Porsi"),
    ("Porsi lauknya cukup untuk harga segitu.", "Porsi"),
    ("Staf ramah dan cepat merespons.", "Pelayanan"),
    ("Pesanan kami diantar dengan ramah.", "Pelayanan"),
    ("Makanannya datang cepat dan masih hangat.", "Waktu tunggu"),
    ("Pesanan siap tepat waktu.", "Waktu tunggu"),
    ("Meja bersih dan tempatnya nyaman.", "Kebersihan"),
    ("Kemasan rapi dan kuahnya aman.", "Kemasan"),
    ("Pesanan dibungkus rapat.", "Kemasan"),
    ("Rendangnya gurih dan dagingnya lembut.", "Rasa"),
]

NEUTRAL_REVIEWS = [
    ("Rasa makanannya cukup enak.", "Rasa"),
    ("Porsi nasinya bisa sedikit ditambah.", "Porsi"),
    ("Pelayanannya cukup baik saat ramai.", "Pelayanan"),
    ("Pesanan datang dalam waktu yang cukup wajar.", "Waktu tunggu"),
]


def make_reference_tables():
    branches = pd.DataFrame(
        [(*branch[:5], "10:00", "22:00", 25) for branch in BRANCHES],
        columns=["branch_id", "branch_name", "city", "latitude", "longitude",
                 "opening_time", "closing_time", "prep_sla_minutes"],
    )
    table_rows = []
    for branch_id, _, _, _, _, table_count, _ in BRANCHES:
        for number in range(1, table_count + 1):
            seats = 2 if number <= 2 else 6 if number == table_count else 4
            table_rows.append((f"{branch_id}-T{number:02d}", branch_id, f"T{number:02d}", seats))
    tables = pd.DataFrame(table_rows, columns=["table_id", "branch_id", "table_label", "seats"])
    ingredients = pd.DataFrame(
        INGREDIENTS, columns=["ingredient_id", "ingredient_name", "ingredient_category",
                              "unit_cost_idr_per_g"],
    )
    ingredient_cost = ingredients.set_index("ingredient_id")["unit_cost_idr_per_g"].to_dict()
    menu_rows = []
    recipe_rows = []
    for menu_id, name, category, station, price, base_minutes, recipe in MENUS:
        food_cost = 0
        for ingredient_number, grams in recipe.items():
            ingredient_id = f"BHN-{ingredient_number:02d}"
            recipe_rows.append((menu_id, ingredient_id, grams))
            food_cost += ingredient_cost[ingredient_id] * grams
        menu_rows.append((menu_id, name, category, station, price, food_cost, base_minutes))
    menu = pd.DataFrame(
        menu_rows, columns=["menu_id", "menu_name", "category", "station", "unit_price_idr",
                            "unit_food_cost_idr", "base_prep_minutes"],
    )
    recipes = pd.DataFrame(recipe_rows, columns=["menu_id", "ingredient_id", "grams_per_portion"])
    return branches, tables, ingredients, menu, recipes


def choose_items(rng, portions, branch_id):
    main_probabilities = [0.32, 0.29, 0.17, 0.14, 0.08]
    if branch_id == "CBG-02":
        main_probabilities = [0.30, 0.18, 0.32, 0.13, 0.07]
    if rng.random() < 0.94:
        basket = Counter(rng.choice(5, portions, p=main_probabilities))
        drink_count = int(rng.binomial(portions, 0.70))
    else:
        basket = Counter()
        drink_count = portions
    basket.update(rng.choice([7, 8, 9], drink_count, p=[0.55, 0.32, 0.13]))
    if rng.random() < 0.35:
        basket[int(rng.choice([5, 6]))] += int(rng.integers(1, 3))
    if rng.random() < 0.23:
        basket[int(rng.choice([10, 11]))] += 1
    return sorted(basket.items())


def review_order(rng, order_id, paid_at, minutes, service, dish_names):
    is_late = minutes > 25
    if rng.random() >= (0.39 if is_late else 0.28):
        return None
    score = int(rng.choice([1, 2, 3, 4, 5], p=(
        [0.08, 0.30, 0.35, 0.19, 0.08] if is_late else [0.01, 0.05, 0.13, 0.39, 0.42]
    )))
    if score <= 2:
        candidates = NEGATIVE_REVIEWS if is_late else NEGATIVE_REVIEWS[4:]
        if service == "Dine-in":
            candidates = [entry for entry in candidates if entry[1] != "Kemasan"]
    elif score == 3:
        candidates = NEUTRAL_REVIEWS
    else:
        candidates = [
            (comment, topic) for comment, topic in POSITIVE_REVIEWS
            if (service == "Dine-in" or topic != "Kebersihan")
            and (service != "Dine-in" or topic != "Kemasan")
            and (not is_late or topic != "Waktu tunggu")
            and (not comment.startswith("Ayamnya") or any("Ayam" in dish for dish in dish_names))
            and (not comment.startswith("Sambal hijaunya") or "Nasi Ayam Lado Hijau" in dish_names)
            and (not comment.startswith("Rendangnya") or "Nasi Rendang Sapi" in dish_names)
        ]
    comment, topic = candidates[int(rng.integers(len(candidates)))]
    if rng.random() < 0.25 and score >= 4:
        comment += str(rng.choice([" Terima kasih.", " Saya akan pesan lagi.", " Semoga konsisten."]))
    return (order_id, paid_at + timedelta(minutes=int(rng.integers(5, 180))), score, topic, comment)


def make_transactions(rng, menu, tables):
    order_rows, item_rows, feedback_rows = [], [], []
    menu_records = list(menu.itertuples(index=False))
    opening = timedelta(hours=10)
    for day in DATES:
        weekend = day.dayofweek >= 5
        for branch_id, _, _, _, _, _, baseline in BRANCHES:
            branch_tables = list(tables.loc[tables["branch_id"] == branch_id]
                                 .sort_values(["seats", "table_id"]).itertuples(index=False))
            available_at = {table.table_id: day for table in branch_tables}
            order_count = int(rng.poisson(baseline * (1.32 if weekend else 1.0)))
            lunch = rng.random(order_count) < (0.51 if weekend else 0.56)
            order_offsets = np.clip(
                rng.normal(np.where(lunch, 155, 480), np.where(lunch, 58, 73)).round(), 0, 605
            ).astype(int)
            for offset in sorted(order_offsets):
                ordered_at = day + opening + timedelta(minutes=int(offset))
                order_id = f"ORD-{len(order_rows) + 1:05d}"
                service = str(rng.choice(["Dine-in", "Takeaway", "Delivery"], p=[0.61, 0.24, 0.15]))
                cancelled = rng.random() < (0.045 if service == "Delivery" else 0.026)
                table_id, seated_at, released_at, party_size = None, None, None, None
                if service == "Dine-in":
                    party_size = int(rng.choice([1, 2, 3, 4, 5, 6], p=[0.08, 0.40, 0.22, 0.21, 0.06, 0.03]))
                    if not cancelled:
                        table = next((table for table in branch_tables if table.seats >= party_size
                                      and available_at[table.table_id] <= ordered_at), None)
                        if table is None:
                            service = "Takeaway"
                        else:
                            table_id = table.table_id
                            seated_at = max(day + opening, available_at[table_id],
                                            ordered_at - timedelta(minutes=3))
                portions = party_size or int(rng.choice([1, 2, 3, 4], p=[0.43, 0.39, 0.14, 0.04]))
                if service != "Dine-in":
                    party_size = None
                peak = 120 <= offset < 210 or 435 <= offset < 540
                queue = int(rng.integers(1, 5)) + (int(rng.integers(2, 8)) if peak else 0)
                ready_times, dish_names = [], []
                revenue, food_cost = 0, 0
                for menu_index, quantity in choose_items(rng, portions, branch_id):
                    dish = menu_records[menu_index]
                    dish_names.append(dish.menu_name)
                    started, finished = None, None
                    line_revenue, line_cost = 0, 0
                    if not cancelled:
                        station_delay = 7 if branch_id == "CBG-02" and dish.station == "Bakar" else 0
                        weekend_delay = 4 if weekend and peak and dish.station != "Bar" else 0
                        line_minutes = max(2, dish.base_prep_minutes + quantity - 1
                                           + station_delay + weekend_delay + int(rng.integers(-3, 5)))
                        started = ordered_at + timedelta(minutes=queue + int(rng.integers(0, 3)))
                        finished = started + timedelta(minutes=line_minutes)
                        ready_times.append(finished)
                        line_revenue = quantity * dish.unit_price_idr
                        line_cost = quantity * dish.unit_food_cost_idr
                        revenue += line_revenue
                        food_cost += line_cost
                    item_rows.append((
                        f"LIN-{len(item_rows) + 1:06d}", order_id, dish.menu_id, quantity,
                        dish.unit_price_idr, dish.unit_food_cost_idr, line_revenue, line_cost,
                        started, finished,
                    ))
                ready_at, prep_minutes, paid_at, payment_method, cancelled_at, reason = (
                    None, None, None, None, None, None
                )
                if cancelled:
                    cancelled_at = ordered_at + timedelta(minutes=int(rng.integers(1, 6)))
                    reason = str(rng.choice(["Berubah pikiran", "Pembayaran gagal", "Pesanan ganda"]))
                else:
                    ready_at = max(ready_times)
                    prep_minutes = (ready_at - ordered_at) // timedelta(minutes=1)
                    if table_id:
                        dining_minutes = int(rng.integers(19, 45)) + 2 * party_size
                        paid_at = ready_at + timedelta(minutes=dining_minutes)
                        released_at = paid_at + timedelta(minutes=int(rng.integers(1, 5)))
                        available_at[table_id] = released_at
                    else:
                        paid_at = ready_at + timedelta(minutes=int(rng.integers(1, 7)))
                    payment_method = ("Aplikasi" if service == "Delivery" else
                                      str(rng.choice(["QRIS", "Tunai", "Kartu"], p=[0.60, 0.29, 0.11])))
                    feedback = review_order(rng, order_id, paid_at, prep_minutes, service, dish_names)
                    if feedback:
                        feedback_rows.append((f"ULS-{len(feedback_rows) + 1:05d}", *feedback))
                order_rows.append((
                    order_id, branch_id, table_id, day.date(), service, party_size,
                    "Dibatalkan" if cancelled else "Selesai", ordered_at, ready_at, paid_at, cancelled_at,
                    seated_at, released_at, prep_minutes, payment_method, reason, revenue, food_cost,
                ))

    orders = pd.DataFrame(
        order_rows, columns=["order_id", "branch_id", "table_id", "order_date", "service_type",
                             "party_size", "order_status", "ordered_at", "ready_at", "paid_at",
                             "cancelled_at", "table_seated_at", "table_released_at", "prep_minutes",
                             "payment_method", "cancellation_reason", "revenue_idr", "food_cost_idr"],
    ).astype({"party_size": "Int64", "prep_minutes": "Int64"})
    items = pd.DataFrame(
        item_rows, columns=["line_id", "order_id", "menu_id", "quantity", "unit_price_idr",
                            "unit_food_cost_idr", "line_revenue_idr", "line_food_cost_idr",
                            "prep_started_at", "item_ready_at"],
    )
    feedback = pd.DataFrame(
        feedback_rows, columns=["feedback_id", "order_id", "reviewed_at", "rating", "topic", "comment"]
    )
    return orders, items, feedback


def make_inventory(rng, orders, items, recipes, ingredients):
    completed = orders.loc[orders["order_status"] == "Selesai", ["order_id", "branch_id", "order_date"]]
    usage = completed.merge(items[["order_id", "menu_id", "quantity"]], on="order_id")
    usage = usage.merge(recipes, on="menu_id")
    usage["used_g"] = usage["quantity"] * usage["grams_per_portion"]
    usage = usage.groupby(["branch_id", "ingredient_id", "order_date"])["used_g"].sum()
    rows = []
    waste_choices = ["Sisa persiapan", "Kelebihan persiapan", "Kualitas bahan menurun"]

    for branch_id, _, _, _, _, _, _ in BRANCHES:
        for ingredient in ingredients.itertuples(index=False):
            daily_usage = usage.loc[branch_id, ingredient.ingredient_id]
            average = float(daily_usage.sum() / len(DATES))
            reorder_point = max(50, int(average * 0.65))
            opening = round(average * 2.4)
            for day in DATES:
                date = day.date()
                used = int(daily_usage.get(date, 0))
                excess_preparation = (
                    branch_id == "CBG-02" and ingredient.ingredient_id in {"BHN-08", "BHN-12"}
                    and day.dayofweek >= 5
                )
                waste_percent = rng.uniform(0.12, 0.23) if excess_preparation else rng.uniform(0.005, 0.058)
                waste = round(used * waste_percent) if rng.random() < 0.62 or excess_preparation else 0
                waste_reason = None
                if waste:
                    waste_reason = waste_choices[1] if excess_preparation else str(
                        rng.choice(waste_choices, p=[0.63, 0.25, 0.12])
                    )
                required = used + waste
                target_stock = round(average * rng.uniform(1.65, 2.75))
                received = max(required, target_stock) - opening if opening < required else 0
                closing = opening + received - required
                rows.append((date, branch_id, ingredient.ingredient_id, opening, received, used,
                             waste, closing, reorder_point, waste_reason))
                opening = closing
    return pd.DataFrame(
        rows, columns=["stock_date", "branch_id", "ingredient_id", "opening_g", "received_g",
                       "used_g", "waste_g", "closing_g", "reorder_point_g", "waste_reason"],
    )


def add_raw_issues(rng, orders, items):
    raw_orders = orders.copy()
    raw_items = items.copy()
    raw_orders["ordered_at"] = raw_orders["ordered_at"].dt.strftime("%Y-%m-%d %H:%M:%S")
    raw_items["unit_price_idr"] = raw_items["unit_price_idr"].astype(str)
    eligible = raw_orders.index[raw_orders["payment_method"].isin(["QRIS", "Tunai", "Kartu"])]
    groups = np.split(rng.choice(eligible, 40, replace=False), [12, 26, 35])
    missing, variant, mixed_date, outlier = groups
    raw_orders.loc[missing, "payment_method"] = None
    raw_orders.loc[variant, "order_status"] = " SELESAI "
    raw_orders.loc[mixed_date, "ordered_at"] = orders.loc[mixed_date, "ordered_at"].dt.strftime(
        "%d/%m/%Y %H:%M:%S"
    )
    raw_orders.loc[outlier, "prep_minutes"] = 999
    string_prices = rng.choice(raw_items.index, 11, replace=False)
    raw_items.loc[string_prices, "unit_price_idr"] = items.loc[string_prices, "unit_price_idr"].map(
        lambda price: f"Rp {price:,}".replace(",", ".")
    )
    used_orders = set(raw_orders.loc[np.concatenate(groups), "order_id"])
    order_duplicates = raw_orders.loc[~raw_orders["order_id"].isin(used_orders)].sample(
        n=10, random_state=SEED
    )
    item_duplicates = raw_items.drop(index=string_prices).sample(n=13, random_state=SEED)
    return (pd.concat([raw_orders, order_duplicates], ignore_index=True),
            pd.concat([raw_items, item_duplicates], ignore_index=True))


def clean_transactions(raw_orders, raw_items):
    log = []

    def record(table, issue, count, remaining, method):
        log.append((table, issue, int(count), int(remaining), method))

    orders = raw_orders.drop_duplicates(subset="order_id").copy()
    items = raw_items.drop_duplicates(subset="line_id").copy()
    record("orders", "ID pesanan duplikat", raw_orders["order_id"].duplicated().sum(),
           orders["order_id"].duplicated().sum(), "Pertahankan salinan pertama dari baris identik")
    record("order_items", "ID rincian duplikat", raw_items["line_id"].duplicated().sum(),
           items["line_id"].duplicated().sum(), "Pertahankan salinan pertama dari baris identik")
    normalized = orders["order_status"].str.strip().str.capitalize()
    count = orders["order_status"].ne(normalized).sum()
    orders["order_status"] = normalized
    completed = orders["order_status"] == "Selesai"
    record("orders", "Format status tidak konsisten", count,
           (~normalized.isin(["Selesai", "Dibatalkan"])).sum(),
           "Hilangkan spasi luar dan seragamkan kapitalisasi")
    missing = completed & orders["payment_method"].isna()
    orders.loc[missing, "payment_method"] = "Tidak tercatat"
    record("orders", "Metode bayar pesanan selesai kosong", missing.sum(),
           (completed & orders["payment_method"].isna()).sum(),
           "Gunakan kategori Tidak tercatat agar frekuensi metode riil tidak terdistorsi")
    iso_dates = pd.to_datetime(orders["ordered_at"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
    mixed_format = iso_dates.isna()
    iso_dates.loc[mixed_format] = pd.to_datetime(
        orders.loc[mixed_format, "ordered_at"], format="%d/%m/%Y %H:%M:%S"
    )
    orders["ordered_at"] = iso_dates
    record("orders", "Format waktu pemesanan tidak konsisten", mixed_format.sum(),
           orders["ordered_at"].isna().sum(), "Ubah kedua format tanggal menjadi ISO 8601")
    ready_at = pd.to_datetime(orders["ready_at"], format="%Y-%m-%d %H:%M:%S")
    expected_minutes = (ready_at - orders["ordered_at"]).dt.total_seconds().div(60).astype("Int64")
    inconsistent = completed & orders["prep_minutes"].astype("Int64").ne(expected_minutes)
    orders["prep_minutes"] = expected_minutes
    record("orders", "Durasi persiapan tidak cocok dengan waktu kejadian", inconsistent.sum(),
           (completed & orders["prep_minutes"].ne(expected_minutes)).sum(),
           "Hitung kembali menit dari waktu pesanan masuk sampai siap")
    price_text = items["unit_price_idr"].astype(str)
    formatted_price = ~price_text.str.fullmatch(r"[0-9]+")
    items["unit_price_idr"] = pd.to_numeric(
        price_text.str.replace("Rp ", "", regex=False).str.replace(".", "", regex=False)
    )
    record("order_items", "Harga satuan berformat teks rupiah", formatted_price.sum(),
           items["unit_price_idr"].isna().sum(), "Buang awalan Rp dan pemisah ribuan, lalu ubah ke integer")
    audit = pd.DataFrame(log, columns=["table", "issue", "before_count", "after_count", "method"])
    return orders, items, audit


def main():
    rng = np.random.default_rng(SEED)
    branches, tables, ingredients, menu, recipes = make_reference_tables()
    orders, items, feedback = make_transactions(rng, menu, tables)
    inventory = make_inventory(rng, orders, items, recipes, ingredients)
    reference = {
        "branches": branches, "tables": tables, "ingredients": ingredients, "menu": menu,
        "recipes": recipes, "inventory_daily": inventory, "feedback": feedback,
    }

    raw_orders, raw_items = add_raw_issues(rng, orders, items)
    raw_dir = DATA_DIR / "raw"
    raw_dir.mkdir(exist_ok=True)
    for name, frame in {**reference, "orders": raw_orders, "order_items": raw_items}.items():
        frame.to_csv(raw_dir / f"{name}.csv", index=False)

    clean_orders, clean_items, audit = clean_transactions(
        pd.read_csv(raw_dir / "orders.csv", dtype={"party_size": "Int64", "prep_minutes": "Int64"}),
        pd.read_csv(raw_dir / "order_items.csv", dtype={"unit_price_idr": str}),
    )
    clean_dir = DATA_DIR / "clean"
    clean_dir.mkdir(exist_ok=True)
    for name, frame in {**reference, "orders": clean_orders, "order_items": clean_items}.items():
        frame.to_csv(clean_dir / f"{name}.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
    audit.to_csv(DATA_DIR / "cleaning_log.csv", index=False)


if __name__ == "__main__":
    main()

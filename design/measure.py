"""Check the synthetic dataset and calculate the assumptions used in Figma."""

import json
from pathlib import Path

import pandas as pd


DESIGN = Path(__file__).resolve().parent
DATA = DESIGN.parent / "data" / "clean"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_data():
    data = {file.stem: pd.read_csv(file) for file in sorted(DATA.glob("*.csv"))}
    keys = {
        "branches": ["branch_id"],
        "tables": ["table_id"],
        "orders": ["order_id"],
        "order_items": ["line_id"],
        "menu": ["menu_id"],
        "recipes": ["menu_id", "ingredient_id"],
        "ingredients": ["ingredient_id"],
        "inventory_daily": ["stock_date", "branch_id", "ingredient_id"],
        "feedback": ["feedback_id"],
    }
    relations = [
        ("tables", "branches", "branch_id"),
        ("orders", "branches", "branch_id"),
        ("orders", "tables", "table_id"),
        ("order_items", "orders", "order_id"),
        ("order_items", "menu", "menu_id"),
        ("recipes", "menu", "menu_id"),
        ("recipes", "ingredients", "ingredient_id"),
        ("inventory_daily", "branches", "branch_id"),
        ("inventory_daily", "ingredients", "ingredient_id"),
        ("feedback", "orders", "order_id"),
    ]
    for name, fields in keys.items():
        key = data[name][fields]
        require(key.notna().all().all() and not key.duplicated().any(), f"Kunci duplikat atau kosong pada {name}")
    for child, parent, field in relations:
        require(data[child][field].dropna().isin(data[parent][field]).all(), f"Relasi putus pada {child}.{field}")
    return data


def measure(data):
    orders = data["orders"]
    items = data["order_items"]
    branches = data["branches"].set_index("branch_id")
    inventory = data["inventory_daily"]
    menu = data["menu"].set_index("menu_id")
    tables = data["tables"]

    all_dates = pd.to_datetime(orders["order_date"])
    dates = (all_dates.min(), all_dates.max())
    days = int(all_dates.nunique())
    completed = orders[orders["order_status"].eq("Selesai")].copy()
    require(len(completed) >= 500 and days >= 7 and len(data) >= 3, "Syarat minimum dataset")
    require(days == (dates[1] - dates[0]).days + 1, "Ada hari yang tidak tercakup dalam periode")
    completed["is_late"] = completed["prep_minutes"] > completed["branch_id"].map(branches["prep_sla_minutes"])
    totals = items.groupby("order_id").agg(revenue=("line_revenue_idr", "sum"),
                                          cost=("line_food_cost_idr", "sum"))
    require(totals["revenue"].equals(orders.set_index("order_id")["revenue_idr"].sort_index()),
            "Omzet pesanan berbeda dari rincian")
    require(totals["cost"].equals(orders.set_index("order_id")["food_cost_idr"].sort_index()),
            "Biaya pesanan berbeda dari rincian")
    require((inventory["opening_g"] + inventory["received_g"] - inventory["used_g"] -
             inventory["waste_g"]).eq(inventory["closing_g"]).all(), "Neraca stok tidak seimbang")

    occupied = completed.loc[completed["table_id"].notna()]
    seated = pd.to_datetime(occupied["table_seated_at"])
    released = pd.to_datetime(occupied["table_released_at"])
    used_minutes = (released - seated).dt.total_seconds().sum() / 60
    daily_minutes = (pd.to_timedelta(branches["closing_time"] + ":00") -
                     pd.to_timedelta(branches["opening_time"] + ":00")).dt.total_seconds() / 60
    available_minutes = days * tables["branch_id"].map(daily_minutes).sum()
    revenue = int(completed["revenue_idr"].sum())
    cost = int(completed["food_cost_idr"].sum())
    latest_stock = inventory[inventory["stock_date"].eq(inventory["stock_date"].max())]
    stock_risk = latest_stock["closing_g"].lt(latest_stock["reorder_point_g"])
    waste_total = inventory["used_g"] + inventory["waste_g"]
    high_waste = inventory["waste_g"].gt(waste_total * 0.10)
    margins = 100 * (1 - menu["unit_food_cost_idr"] / menu["unit_price_idr"])
    sales = items[items["line_revenue_idr"].gt(0)].groupby("menu_id")["line_revenue_idr"].sum()
    low_margin = margins.loc[margins.index.isin(sales.index) & margins.lt(25)]

    branch_result = completed.groupby("branch_id")["is_late"].agg(["size", "sum", "mean"])
    branch_metrics = [
        {
            "name": branches.at[branch_id, "branch_name"],
            "revenue_idr": int(orders.loc[orders["branch_id"].eq(branch_id), "revenue_idr"].sum()),
            "completed": int(row["size"]),
            "late": int(row["sum"]),
            "late_pct": round(float(row["mean"]) * 100, 2),
            "critical_stock": int((latest_stock["branch_id"].eq(branch_id) & stock_risk).sum()),
        }
        for branch_id, row in branch_result.iterrows()
    ]
    rates = completed.groupby(pd.to_datetime(completed["ordered_at"]).dt.hour)["is_late"].mean()
    occupancy_by_hour = {}
    for hour in range(10, 22):
        start = seated.dt.normalize() + pd.Timedelta(hours=hour)
        end = start + pd.Timedelta(hours=1)
        overlap = (pd.concat([released, end], axis=1).min(axis=1) -
                   pd.concat([seated, start], axis=1).max(axis=1)).dt.total_seconds().clip(lower=0)
        available_seconds = len(tables) * days * 3600
        occupancy_by_hour[f"{hour:02}:00"] = round(100 * float(overlap.sum()) / available_seconds, 2)
    result = {
        "period": {"from": dates[0].date().isoformat(), "to": dates[1].date().isoformat(), "days": days},
        "tables": {name: len(frame) for name, frame in data.items()},
        "kpis": {
            "revenue_idr": revenue,
            "orders": len(orders),
            "completed_orders": len(completed),
            "cancelled_orders": len(orders) - len(completed),
            "prep_minutes": round(float(completed["prep_minutes"].mean()), 2),
            "late_orders": int(completed["is_late"].sum()),
            "late_pct": round(float(completed["is_late"].mean()) * 100, 2),
            "occupancy_pct": round(100 * used_minutes / available_minutes, 2),
            "margin_pct": round(100 * (revenue - cost) / revenue, 2),
            "waste_kg": round(float(inventory["waste_g"].sum()) / 1000, 3),
        },
        "targets": {
            "revenue_growth_pct": 5, "orders": 2200, "prep_minutes": 21,
            "late_pct_max": 10, "occupancy_pct_min": 18, "margin_pct_min": 57, "waste_kg_max": 45,
        },
        "rules": {
            "late": {"branch_rate_gt_pct": 10, "triggered_branches": int(branch_result["mean"].gt(0.10).sum())},
            "margin": {"menu_unit_margin_lt_pct": 25, "matches": {
                menu.at[key, "menu_name"]: round(float(value), 2) for key, value in low_margin.items()
            }},
            "stock": {"date": str(latest_stock["stock_date"].max()), "operator": "closing_g < reorder_point_g",
                      "critical_records": int(stock_risk.sum()), "compared_records": len(latest_stock)},
            "waste": {"ingredient_branch_day_rate_gt_pct": 10, "triggered_records": int(high_waste.sum())},
        },
        "charts": {
            "daily_revenue_idr": {day: int(value) for day, value in orders.groupby("order_date")["revenue_idr"].sum().items()},
            "branches": branch_metrics,
            "late_by_hour_pct": {f"{hour:02}:00": round(float(value) * 100, 2) for hour, value in rates.items()},
            "table_occupancy_by_hour_pct": occupancy_by_hour,
            "menu_revenue": {menu.at[key, "menu_name"]: int(value) for key, value in sales.nlargest(5).items()},
            "menu_margin_pct": {menu.at[key, "menu_name"]: round(float(value), 2)
                                for key, value in margins.sort_values().head(5).items()},
        },
    }
    return result


if __name__ == "__main__":
    metrics = measure(load_data())
    (DESIGN / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")

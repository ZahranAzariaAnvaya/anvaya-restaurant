"""KPI, table occupancy, and the four dashboard business rules."""

from datetime import date, time

import numpy as np
import pandas as pd


def number(value, digits=0):
    if pd.isna(value):
        return "—"
    return f"{value:,.{digits}f}".translate(str.maketrans(",.", ".,"))


def rupiah(value):
    return f"Rp{number(value)}" if pd.notna(value) else "—"


def with_unit(value, unit, digits=0):
    return f"{number(value, digits)}{unit}" if pd.notna(value) else "—"


def ratio(numerator, denominator):
    return numerator / denominator if denominator else np.nan


def percent(value, digits=2):
    return with_unit(value * 100, "%", digits)


MONTHS = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


def short_date(value):
    return f"{value.day} {MONTHS[value.month - 1]}"


def overlap_seconds(stays, starts, ends):
    seated = stays["table_seated_at"]
    released = stays["table_released_at"]
    actual_start = seated.where(seated.ge(starts), starts)
    actual_end = released.where(released.le(ends), ends)
    return (actual_end - actual_start).dt.total_seconds().clip(lower=0).sum()


def period_occupancy(selection):
    tables = selection.tables
    stays = selection.stays.merge(
        tables[["table_id", "opening_time_offset", "closing_time_offset"]],
        on="table_id", how="inner", validate="many_to_one",
    )
    duration = tables["closing_time_offset"] - tables["opening_time_offset"]
    available = duration.dt.total_seconds().sum() * selection.scope.days
    if not available:
        return np.nan
    occupied = 0
    for day in pd.date_range(selection.scope.start, selection.scope.end):
        starts = day + stays["opening_time_offset"]
        ends = day + stays["closing_time_offset"]
        relevant = stays["table_seated_at"].lt(ends) & stays["table_released_at"].gt(starts)
        occupied += overlap_seconds(stays.loc[relevant], starts[relevant], ends[relevant])
    return occupied / available


def table_snapshot(selection, branch, day: date, time_at: time):
    tables = selection.tables[selection.tables["branch_id"].eq(branch)].copy()
    instant = pd.Timestamp.combine(day, time_at)
    stays = selection.stays[selection.stays["branch_id"].eq(branch)]
    active = stays[stays["table_seated_at"].le(instant) & stays["table_released_at"].gt(instant)]
    tables["occupied"] = tables["table_id"].isin(active["table_id"])
    return tables.sort_values("table_label")


def hourly_occupancy(selection, branch, day):
    tables = selection.tables[selection.tables["branch_id"].eq(branch)]
    if tables.empty:
        return pd.DataFrame(columns=["jam", "okupansi"])
    stays = selection.stays[selection.stays["branch_id"].eq(branch)]
    opening = pd.Timestamp(day) + tables["opening_time_offset"].iloc[0]
    closing = pd.Timestamp(day) + tables["closing_time_offset"].iloc[0]
    rows = []
    for start in pd.date_range(opening.floor("h"), closing, freq="h", inclusive="left"):
        start_open = max(opening, start)
        end_open = min(closing, start + pd.Timedelta(hours=1))
        available = len(tables) * (end_open - start_open).total_seconds()
        occupied = overlap_seconds(stays, start_open, end_open)
        rows.append({"jam": start.strftime("%H:%M"), "okupansi": ratio(occupied, available)})
    return pd.DataFrame(rows)


def summarize(selection):
    completed = selection.completed
    sold = selection.sold
    revenue = int(sold["line_revenue_idr"].sum())
    cost = int(sold["line_food_cost_idr"].sum())
    return {
        "revenue": revenue,
        "cost": cost,
        "orders": len(selection.orders),
        "completed": len(completed),
        "cancelled": int(selection.orders["order_status"].eq("Dibatalkan").sum()),
        "avg_prep": completed["prep_minutes"].mean(),
        "late_rate": completed["is_late"].mean(),
        "occupancy": period_occupancy(selection),
        "margin": ratio(revenue - cost, revenue),
        "waste_kg": selection.inventory["waste_g"].sum() / 1000,
    }


def recent_stock(inventory):
    rows = inventory[inventory["stock_date"].eq(inventory["stock_date"].max())].copy()
    rows["shortfall_g"] = (rows["reorder_point_g"] - rows["closing_g"]).clip(lower=0)
    return rows.sort_values("shortfall_g", ascending=False)


def menu_performance(sold):
    result = sold.groupby(["menu_id", "menu_name", "category"], as_index=False).agg(
        portions=("quantity", "sum"), revenue=("line_revenue_idr", "sum"),
        cost=("line_food_cost_idr", "sum"),
    )
    result["margin"] = (result["revenue"] - result["cost"]).div(result["revenue"].replace(0, np.nan))
    return result


def insight_rules(selection):
    completed = selection.completed
    late = completed.groupby("branch_name")["is_late"].mean()
    late = late[late.gt(0.10)].sort_values(ascending=False)

    menu = menu_performance(selection.sold).sort_values("margin")
    low_margin = menu[menu["margin"].lt(0.25)]

    stock = recent_stock(selection.inventory)
    low_stock = stock[stock["shortfall_g"].gt(0)]

    inventory = selection.inventory
    material_used = inventory["used_g"] + inventory["waste_g"]
    high_waste = inventory[inventory["waste_g"].gt(material_used * 0.10)]

    return (
        ("Keterlambatan", len(late), f"{late.index[0]} · {percent(late.iloc[0])}" if len(late) else "Ambang 10% per cabang",
         "Periksa jam sibuk dan durasi tiap stasiun.", not completed.empty),
        ("Margin rendah", len(low_margin),
         f"{low_margin.iloc[0]['menu_name']} · {percent(low_margin.iloc[0]['margin'])}" if len(low_margin) else "Ambang 25% per menu",
         "Tinjau resep, harga jual, dan biaya bahan.", not menu.empty),
        ("Stok rendah", len(low_stock),
         f"{number(len(low_stock))} dari {number(len(stock))} saldo di bawah batas",
         "Prioritaskan bahan dengan kekurangan terbesar.", not stock.empty),
        ("Limbah tinggi", len(high_waste), f"{number(len(high_waste))} catatan melampaui ambang 10%",
         "Periksa bahan dan alasan limbah sebelum layanan berikutnya.", not inventory.empty),
    )

"""Read the clean CSVs and filter at the appropriate level of detail."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "clean"

DATE_COLUMNS = {
    "orders": ["order_date", "ordered_at", "ready_at", "paid_at", "cancelled_at",
               "table_seated_at", "table_released_at"],
    "order_items": ["prep_started_at", "item_ready_at"],
    "feedback": ["reviewed_at"],
    "inventory_daily": ["stock_date"],
}


@dataclass(frozen=True)
class Scope:
    start: date
    end: date
    branch: str | None = None
    category: str | None = None

    @property
    def days(self):
        return (self.end - self.start).days + 1


@dataclass
class Selection:
    scope: Scope
    branches: pd.DataFrame
    orders: pd.DataFrame
    lines: pd.DataFrame
    inventory: pd.DataFrame
    tables: pd.DataFrame
    stays: pd.DataFrame
    reviews: pd.DataFrame

    @property
    def completed(self):
        return self.orders[self.orders["order_status"].eq("Selesai")]

    @property
    def sold(self):
        return self.lines[self.lines["order_status"].eq("Selesai")]


def load_data():
    names = ("branches", "tables", "orders", "order_items", "menu", "recipes",
             "ingredients", "inventory_daily", "feedback")
    data = {}
    for name in names:
        frame = pd.read_csv(DATA_DIR / f"{name}.csv")
        for column in DATE_COLUMNS.get(name, ()):
            frame[column] = pd.to_datetime(frame[column], errors="raise")
        data[name] = frame

    branches = data["branches"]
    for col in ("opening_time", "closing_time"):
        branches[col + "_offset"] = pd.to_timedelta(branches[col] + ":00")

    orders = data["orders"].merge(
        branches[["branch_id", "branch_name", "prep_sla_minutes"]],
        on="branch_id", how="left", validate="many_to_one",
    )
    orders["hour"] = orders["ordered_at"].dt.hour
    orders["is_late"] = orders["order_status"].eq("Selesai") & orders["prep_minutes"].gt(
        orders["prep_sla_minutes"]
    )
    data["orders"] = orders

    lines = data["order_items"].merge(
        data["menu"][["menu_id", "menu_name", "category", "station"]],
        on="menu_id", how="left", validate="many_to_one",
    ).merge(
        orders[["order_id", "branch_id", "branch_name", "order_date", "order_status", "hour"]],
        on="order_id", how="left", validate="many_to_one",
    )
    lines["station_minutes"] = (lines["item_ready_at"] - lines["prep_started_at"]).dt.total_seconds() / 60
    data["order_items"] = lines

    data["inventory_daily"] = data["inventory_daily"].merge(
        data["ingredients"], on="ingredient_id", how="left", validate="many_to_one",
    ).merge(
        branches[["branch_id", "branch_name"]], on="branch_id", how="left", validate="many_to_one",
    )
    data["tables"] = data["tables"].merge(
        branches[["branch_id", "branch_name", "opening_time_offset", "closing_time_offset"]],
        on="branch_id", how="left", validate="many_to_one",
    )
    return data


def select(data, scope):
    start = pd.Timestamp(scope.start)
    end = pd.Timestamp(scope.end)
    branches = data["branches"]
    if scope.branch is not None:
        branches = branches[branches["branch_id"].eq(scope.branch)]
    branch_ids = branches["branch_id"]

    orders = data["orders"]
    orders = orders[orders["branch_id"].isin(branch_ids) & orders["order_date"].between(start, end)]
    lines = data["order_items"]
    lines = lines[lines["order_id"].isin(orders["order_id"])]
    if scope.category is not None:
        lines = lines[lines["category"].eq(scope.category)]
        orders = orders[orders["order_id"].isin(lines["order_id"])]

    inventory = data["inventory_daily"]
    inventory = inventory[inventory["branch_id"].isin(branch_ids) & inventory["stock_date"].between(start, end)]
    tables = data["tables"][data["tables"]["branch_id"].isin(branch_ids)]

    # Table sessions are independent of menu category and may cross midnight.
    stays = data["orders"].dropna(subset=["table_id", "table_seated_at", "table_released_at"])
    stays = stays[
        stays["table_id"].isin(tables["table_id"])
        & stays["table_seated_at"].lt(end + pd.Timedelta(days=1))
        & stays["table_released_at"].gt(start)
    ]
    reviews = data["feedback"][data["feedback"]["order_id"].isin(orders["order_id"])]
    return Selection(scope, branches, orders, lines, inventory, tables, stays, reviews)

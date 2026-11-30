"""Run with `python -m streamlit run app/main.py` from the project root."""

from pathlib import Path
import sys

import streamlit as st

# Streamlit Community Cloud can load this entrypoint with only app/ on sys.path.
project_root = str(Path(__file__).resolve().parents[1])
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from app import views
from src.data import ROOT, Scope, load_data, select
from src.metrics import short_date, summarize


PAGES = {
    "Ringkasan": ("Pantau penjualan, layanan, dan tindakan prioritas.", views.render_overview),
    "Pesanan": ("Telusuri transaksi berdasarkan waktu, cabang, dan status.", views.render_orders),
    "Meja": ("Lihat status meja dan okupansi pada waktu yang dipilih.", views.render_tables),
    "Dapur": ("Temukan jam dan stasiun dengan waktu persiapan terpanjang.", views.render_kitchen),
    "Inventaris": ("Periksa saldo bahan, prioritas restok, dan limbah.", views.render_inventory),
    "Penjualan": ("Lihat tren pendapatan serta kontribusi cabang dan menu.", views.render_sales),
    "Biaya & Keuntungan": ("Bandingkan harga jual, biaya bahan, dan margin per porsi.", views.render_profit),
}


def filters(data):
    order_days = data["orders"]["order_date"]
    first = order_days.min().date()
    last = order_days.max().date()
    branches = data["branches"].set_index("branch_id")["branch_name"].to_dict()
    categories = sorted(data["menu"]["category"].dropna().unique())
    with st.container(border=True, key="filter_bar"):
        dates, branch, category = st.columns([1.35, 1, 1], gap="medium")
        picked = dates.date_input(
            "Periode", (first, last), min_value=first, max_value=last, format="DD/MM/YYYY", key="period",
        )
        picked_branch = branch.selectbox(
            "Cabang", [None, *branches], key="branch_filter",
            format_func=lambda value: branches.get(value, "Semua cabang"),
        )
        picked_category = category.selectbox(
            "Kategori menu", [None, *categories], key="category_filter",
            format_func=lambda value: value or "Semua kategori",
        )
    if len(picked) != 2:
        st.info("Pilih tanggal awal dan akhir untuk menerapkan filter.")
        st.stop()
    return Scope(*picked, picked_branch, picked_category)


def main():
    st.set_page_config(
        page_title="Anvaya Restaurant · Dashboard", page_icon="🍽️", layout="wide", initial_sidebar_state="expanded",
    )
    st.html(ROOT / "assets" / "dashboard.css")
    with st.sidebar:
        st.image(str(ROOT / "assets" / "Anvaya Restaurant.svg"), width=235)
        st.radio("Modul dashboard", list(PAGES), key="module", label_visibility="collapsed")
        st.caption("Padang · WIB")

    title = st.session_state.module
    subtitle, render = PAGES[title]
    with st.container(key="page_header"):
        st.title(title)
        st.caption(subtitle)

    data = st.cache_data(show_spinner=False)(load_data)()
    scope = filters(data)
    selection = select(data, scope)
    if scope.category is not None and title in ("Ringkasan", "Meja", "Inventaris"):
        st.caption("Okupansi meja dan stok tetap mengikuti tanggal dan cabang.")
    render(data, selection, summarize(selection))
    branch = selection.branches["branch_name"].iloc[0] if scope.branch else f"{len(selection.branches)} cabang"
    with st.container(key="dashboard_footer"):
        st.caption(f"Anvaya Restaurant · Data sintetis · {short_date(scope.start)}–{short_date(scope.end)} {scope.end.year} · {branch}")


if __name__ == "__main__":
    main()


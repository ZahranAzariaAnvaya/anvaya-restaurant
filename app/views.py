"""Dashboard module layouts."""

from datetime import date, time

import pandas as pd
import streamlit as st

from src import charts, metrics
from src.metrics import number, percent, rupiah, short_date, with_unit


def kpi_row(cards, key, compact=False):
    with st.container(key=f"kpis_{key}"):
        cols = st.columns(len(cards), gap="small")
        for index, (label, value, help_text) in enumerate(cards):
            with cols[index]:
                with st.container(border=True, key=f"kpi_{key}_{index}"):
                    st.metric(label, value, help=help_text or None)
                    if help_text and not compact:
                        st.caption(help_text)


def heading(title, caption=None):
    st.markdown(f"### {title}")
    if caption:
        st.caption(caption)


def draw(fig, key, label):
    st.plotly_chart(fig, width="stretch", theme=None, key=key, alt=label,
                    config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]})


def table(frame, *, height=270):
    st.dataframe(frame, hide_index=True, height=height, width="stretch")


def grouped_bars(frame, by, value, key, axis, *, horizontal=False, show_percent=False):
    draw(charts.bars(frame, by, value, axis, horizontal=horizontal, highlight=True,
                    percent_axis=show_percent), key, axis)


def render_overview(data, selection, totals):
    kpi_row([
        ("Omzet", rupiah(totals["revenue"]), "Pendapatan dari item terjual"),
        ("Pesanan", number(totals["orders"]), "Semua status, dihitung per pesanan"),
        ("Persiapan rata-rata", with_unit(totals["avg_prep"], " mnt", 2), "Dari masuk sampai siap"),
        ("Margin bahan", percent(totals["margin"]), "Setelah biaya bahan"),
    ], "overview")
    kpi_row([
        ("Terlambat", percent(totals["late_rate"]), "Persentase pesanan selesai yang melewati SLA cabang"),
        ("Okupansi", percent(totals["occupancy"]), "Persentase menit meja terpakai selama jam buka"),
        ("Limbah", with_unit(totals["waste_kg"], " kg", 3), "Total limbah bahan dalam periode"),
    ], "support", compact=True)

    left, right = st.columns([1.55, 1], gap="small")
    with left, st.container(border=True, key="panel_trend"):
        heading("Tren omzet", "Pendapatan harian")
        draw(charts.revenue_trend(selection.sold, selection.scope.start, selection.scope.end), "trend", "Tren omzet harian dalam juta rupiah")
    with right, st.container(border=True, key="panel_hour"):
        heading("Pesanan per jam", "Semua status · waktu masuk pesanan")
        by_hour = selection.orders.groupby("hour").size().reindex(range(10, 22), fill_value=0)
        counts = pd.DataFrame({"Jam": [f"{hour:02d}:00" for hour in by_hour.index], "Pesanan": by_hour.values})
        grouped_bars(counts, "Jam", "Pesanan", "peak", "Pesanan")
        if not selection.orders.empty:
            peak = int(by_hour.idxmax())
            st.caption(f"Puncak {peak:02d}.00–{peak:02d}.59 WIB · {number(by_hour.max())} pesanan")

    with st.container(border=True, key="panel_insights"):
        heading("Prioritas operasional")
        for col, (title, count, value, action, applicable) in zip(st.columns(4, gap="small"), metrics.insight_rules(selection)):
            with col:
                st.markdown(f"**{title}**")
                if not applicable:
                    st.caption("Data belum tersedia.")
                elif count:
                    st.write(value)
                    st.caption(action)
                else:
                    st.caption("Di dalam ambang.")

    left, right = st.columns(2, gap="small")
    with left, st.container(border=True, key="panel_top_menu"):
        heading("5 menu terlaris", "Berdasarkan porsi dari pesanan selesai")
        menu = metrics.menu_performance(selection.sold).nlargest(5, "portions")
        if menu.empty:
            st.info("Tidak ada porsi terjual untuk filter ini.")
        else:
            grouped_bars(menu, "menu_name", "portions", "top_menu", "Porsi terjual", horizontal=True)
    with right, st.container(border=True, key="panel_ratings"):
        reviews = selection.reviews
        heading("Rating & ulasan", f"{number(len(reviews))} ulasan sintetis")
        if reviews.empty:
            st.info("Tidak ada ulasan untuk filter ini.")
        else:
            st.metric("Rating rata-rata", f"{number(reviews['rating'].mean(), 2)} / 5")
            draw(charts.ratings(reviews), "rating_distribution", "Jumlah ulasan untuk setiap nilai bintang")
            comment = reviews["comment"].dropna()
            if not comment.empty:
                st.caption(f"“{comment.iloc[0]}”")


def render_orders(data, selection, totals):
    kpi_row([
        ("Total pesanan", number(totals["orders"]), "Semua status"),
        ("Pesanan selesai", number(totals["completed"]), "Dalam periode terpilih"),
        ("Pesanan batal", number(totals["cancelled"]), "Dalam periode terpilih"),
    ], "orders")
    with st.container(border=True, key="panel_orders_table"):
        heading("Daftar pesanan", "Telusuri transaksi yang cocok dengan filter")
        col1, col2 = st.columns([1, 2])
        status = col1.selectbox("Status pesanan", ("Semua status", "Selesai", "Dibatalkan"))
        query = col2.text_input("Cari ID pesanan", placeholder="Contoh ORD-00010").strip()
        orders = selection.orders
        if status != "Semua status":
            orders = orders[orders["order_status"].eq(status)]
        if query:
            orders = orders[orders["order_id"].str.contains(query, case=False, regex=False)]
        if orders.empty:
            st.info("Tidak ada pesanan yang cocok.")
        else:
            columns = {
                "order_id": "ID pesanan", "ordered_at": "Waktu masuk (WIB)", "branch_name": "Cabang",
                "service_type": "Kanal", "order_status": "Status", "payment_method": "Pembayaran",
            }
            shown = orders.sort_values("ordered_at", ascending=False)[list(columns)].rename(columns=columns)
            revenue = selection.lines.groupby("order_id")["line_revenue_idr"].sum()
            shown["Omzet (Rp)"] = shown["ID pesanan"].map(revenue).fillna(0).astype(int)
            table(shown, height=340)
            st.download_button("Unduh daftar pesanan", shown.to_csv(index=False).encode("utf-8-sig"),
                               file_name="anvaya-pesanan.csv", mime="text/csv")
            order_id = st.selectbox("Detail item", options=shown["ID pesanan"].tolist(), index=None,
                                    placeholder="Pilih ID pesanan")
            if order_id:
                items = selection.lines[selection.lines["order_id"].eq(order_id)]
                table(items[["menu_name", "quantity", "line_revenue_idr"]].rename(columns={
                    "menu_name": "Menu", "quantity": "Porsi", "line_revenue_idr": "Omzet (Rp)",
                }), height=200)
    with st.container(border=True, key="panel_order_flow"):
        heading("Alur proses pesanan", "Ketebalan alur menunjukkan jumlah pesanan pada tiap jalur")
        if selection.orders.empty:
            st.info("Alur akan tampil saat ada pesanan.")
        else:
            draw(charts.order_flow(selection.orders), "order_flow", "Pesanan masuk, disiapkan, siap, dan dibayar, atau dibatalkan")


def render_tables(data, selection, totals):
    branches = selection.branches.set_index("branch_id")["branch_name"].to_dict()
    controls = st.columns([1.1, 1, 1], gap="small")
    branch = controls[0].selectbox("Cabang denah", list(branches), format_func=branches.get, key="table_branch")
    snapshot = date(2026, 10, 24)
    default = snapshot if selection.scope.start <= snapshot <= selection.scope.end else selection.scope.end
    day = controls[1].date_input("Tanggal cuplikan", value=default, min_value=selection.scope.start,
                                 max_value=selection.scope.end,
                                 key=f"table_day_{selection.scope.start}_{selection.scope.end}", format="DD/MM/YYYY")
    time_at = controls[2].time_input("Jam cuplikan (WIB)", value=time(12, 30), step=900)
    rooms = metrics.table_snapshot(selection, branch, day, time_at)
    occupied = int(rooms["occupied"].sum())
    kpi_row([
        ("Total meja", number(len(rooms)), f"Kapasitas {branches[branch]}"),
        ("Meja terisi", number(occupied), f"Pada {time_at:%H.%M} WIB"),
        ("Meja tersedia", number(len(rooms) - occupied), f"Pada {time_at:%H.%M} WIB"),
        ("Okupansi saat cuplikan", percent(metrics.ratio(occupied, len(rooms)), 0), "Meja terisi dari total meja"),
    ], "tables")
    left, right = st.columns([1.45, 1], gap="small")
    with left, st.container(border=True, key="panel_floor"):
        heading(f"Denah meja · {branches[branch]}", f"{short_date(day)} {day.year} · {time_at:%H.%M} WIB")
        for offset in range(0, len(rooms), 5):
            for col, room in zip(st.columns(5, gap="small"), rooms.iloc[offset:offset + 5].itertuples()):
                with col, st.container(border=True, key=f"seat_{'busy' if room.occupied else 'free'}_{room.table_id}"):
                    st.markdown(f"**{room.table_label}**")
                    st.write("Terisi" if room.occupied else "Tersedia")
                    st.caption(f"{room.seats} kursi")
        st.caption("Status mengikuti interval penggunaan meja. Meja kembali tersedia pada waktu selesai.")
    with right, st.container(border=True, key="panel_table_hour"):
        heading("Okupansi per jam", "Persentase menit meja terpakai pada tanggal terpilih")
        hourly = metrics.hourly_occupancy(selection, branch, day)
        if not hourly.empty:
            grouped_bars(hourly, "jam", "okupansi", "hourly_occupancy", "Okupansi", show_percent=True)
            peak = hourly.loc[hourly["okupansi"].idxmax()]
            st.caption(f"Puncak {peak['jam']} WIB · {percent(peak['okupansi'])} rata-rata okupansi")


def render_kitchen(data, selection, totals):
    completed = selection.completed
    kpi_row([
        ("Persiapan rata-rata", with_unit(totals["avg_prep"], " mnt", 2), "Dari masuk sampai siap"),
        ("Lewat batas persiapan", number(completed["is_late"].sum()), "Pesanan selesai yang melewati SLA cabang"),
        ("Tingkat keterlambatan", percent(totals["late_rate"]), "Dari semua pesanan selesai pada filter"),
    ], "kitchen")
    left, right = st.columns([1, 1.3], gap="small")
    with left, st.container(border=True, key="panel_late"):
        heading("Keterlambatan per jam", "Porsi pesanan selesai yang melewati SLA")
        late = completed.groupby("hour", as_index=False)["is_late"].mean()
        late["Jam"] = late["hour"].map(lambda hour: f"{hour:02d}:00")
        if late.empty:
            st.info("Belum ada pesanan selesai.")
        else:
            grouped_bars(late, "Jam", "is_late", "kitchen_hour", "Terlambat", show_percent=True)
    with right, st.container(border=True, key="panel_stations"):
        heading("Durasi per stasiun", "Waktu dari mulai dikerjakan hingga item siap")
        if selection.sold.empty:
            st.info("Belum ada item selesai.")
        else:
            draw(charts.stations(selection.sold), "stations", "Box plot waktu pengerjaan menurut stasiun dapur")
    with st.container(border=True, key="panel_histogram"):
        heading("Distribusi waktu persiapan", "Histogram pesanan selesai dan batas persiapan cabang")
        if completed.empty:
            st.info("Belum ada waktu persiapan untuk filter ini.")
        else:
            st.pyplot(charts.prep_histogram(completed), width="stretch")


def render_inventory(data, selection, totals):
    with st.container(key="inventory_controls"):
        options = sorted(data["ingredients"]["ingredient_category"].dropna().unique())
        ingredient_cat = st.selectbox("Kategori bahan", [None, *options],
                                      format_func=lambda value: value or "Semua kategori bahan")
    inventory = selection.inventory
    if ingredient_cat:
        inventory = inventory[inventory["ingredient_category"].eq(ingredient_cat)]
    stock = metrics.recent_stock(inventory)
    low = stock[stock["shortfall_g"].gt(0)]
    waste_kg = inventory["waste_g"].sum() / 1000
    kpi_row([
        ("Jenis bahan", number(inventory["ingredient_id"].nunique()), "Bahan tercatat dalam periode"),
        ("Saldo di bawah batas", number(len(low)), f"Dari {number(len(stock))} saldo terakhir"),
        ("Total limbah", with_unit(waste_kg, " kg", 3), "Berat limbah dalam periode"),
    ], "inventory")
    left, right = st.columns([1.3, 1], gap="small")
    with left, st.container(border=True, key="panel_stock"):
        caption = f"Saldo per {short_date(stock['stock_date'].iloc[0])}" if not stock.empty else None
        heading("Bahan prioritas restok", caption)
        if low.empty:
            st.info("Tidak ada saldo di bawah batas pada filter ini.")
        else:
            columns = {"ingredient_name": "Bahan", "branch_name": "Cabang", "closing_g": "Saldo (g)",
                       "reorder_point_g": "Batas (g)", "shortfall_g": "Kurang (g)"}
            table(low[list(columns)].rename(columns=columns), height=310)
    with right, st.container(border=True, key="panel_waste"):
        heading("Limbah bahan per cabang", "Berat limbah pada periode terpilih")
        waste = inventory.groupby("branch_name", as_index=False)["waste_g"].sum()
        waste["Limbah (kg)"] = waste["waste_g"] / 1000
        if waste.empty:
            st.info("Tidak ada catatan limbah.")
        else:
            grouped_bars(waste.sort_values("Limbah (kg)", ascending=False), "branch_name",
                         "Limbah (kg)", "waste_branch", "Limbah (kg)", horizontal=True)
    with st.container(border=True, key="panel_scatter"):
        heading("Pemakaian dan limbah", "Setiap titik mewakili satu bahan di satu cabang pada satu hari")
        if inventory.empty:
            st.info("Tidak ada catatan persediaan.")
        else:
            draw(charts.material_scatter(inventory), "material_scatter", "Scatter plot pemakaian dan limbah bahan")


def render_sales(data, selection, totals):
    kpi_row([
        ("Omzet", rupiah(totals["revenue"]), "Pendapatan dari item terjual"),
        ("Rata-rata nilai pesanan", rupiah(metrics.ratio(totals["revenue"], totals["completed"])), "Omzet dibagi pesanan selesai"),
        ("Pesanan selesai", number(totals["completed"]), "Dalam periode terpilih"),
    ], "sales")
    with st.container(border=True, key="panel_sales"):
        heading("Penjualan harian", "Omzet per tanggal pada periode terpilih")
        draw(charts.revenue_trend(selection.sold, selection.scope.start, selection.scope.end), "sales_trend", "Tren omzet harian")
    left, right = st.columns(2, gap="small")
    with left, st.container(border=True, key="panel_branch_sales"):
        heading("Kontribusi cabang", "Omzet dari pesanan selesai")
        revenue = selection.sold.groupby("branch_name", as_index=False)["line_revenue_idr"].sum()
        if revenue.empty:
            st.info("Tidak ada omzet pada filter ini.")
        else:
            grouped_bars(revenue.sort_values("line_revenue_idr", ascending=False), "branch_name",
                         "line_revenue_idr", "branch_sales", "Omzet (Rp)", horizontal=True)
    with right, st.container(border=True, key="panel_menu_sales"):
        heading("Menu penyumbang omzet", "Diurutkan menurut pendapatan")
        menu = metrics.menu_performance(selection.sold).nlargest(5, "revenue")
        if menu.empty:
            st.info("Tidak ada menu terjual.")
        else:
            grouped_bars(menu, "menu_name", "revenue", "menu_sales", "Omzet (Rp)", horizontal=True)
    left, right = st.columns([1.15, 1], gap="small")
    with left, st.container(border=True, key="panel_map"):
        heading("Peta cabang di Padang", "Koordinat simulasi · sorot titik untuk melihat omzet")
        basemap = st.toggle("Peta dasar daring", value=False, key="branch_online_basemap",
                           help="Aktifkan untuk melihat peta jalan. Jika panel kosong, gunakan peta lokal dengan mematikan pilihan ini.")
        draw(charts.branch_map(selection.branches, selection.sold, basemap), "branch_map", "Lokasi simulasi cabang Anvaya di Padang")
        if not basemap:
            st.caption("Peta lokal · Garis pantai dari Natural Earth")
    with right, st.container(border=True, key="panel_review_terms"):
        heading("Kata dari ulasan", "Ukuran kata mengikuti frekuensi pada ulasan sintetis")
        terms = charts.review_terms(selection.reviews)
        if terms.empty:
            st.info("Tidak ada kata ulasan untuk filter ini.")
        else:
            draw(charts.word_cloud(terms), "word_cloud", "Kata yang paling sering muncul dalam ulasan")
            with st.expander("Frekuensi kata"):
                table(terms, height=250)


def render_profit(data, selection, totals):
    menu = metrics.menu_performance(selection.sold).sort_values("margin")
    low = menu["margin"].lt(0.25)
    kpi_row([
        ("Margin bahan", percent(totals["margin"]), "Setelah biaya bahan terjual"),
        ("Total biaya bahan", rupiah(totals["cost"]), "Biaya dari item yang terjual"),
        ("Menu bermargin rendah", number(low.sum()), "Margin menu terjual di bawah 25%"),
    ], "profit")
    left, right = st.columns([1.25, 1], gap="small")
    with left, st.container(border=True, key="panel_profit_chart"):
        heading("Margin per menu", "Omzet dikurangi biaya bahan, sebagai persentase omzet")
        if menu.empty:
            st.info("Tidak ada menu terjual pada filter ini.")
        else:
            fig = charts.bars(menu, "menu_name", "margin", "Margin", horizontal=True, percent_axis=True)
            fig.add_vline(x=0.25, line_color=charts.AMBER, line_dash="dash",
                          annotation_text="Batas 25%", annotation_position="top right")
            fig.update_layout(height=max(250, len(menu) * 28 + 58))
            draw(fig, "menu_margin", "Margin bahan per menu dengan batas 25 persen")
    with right, st.container(border=True, key="panel_portion_cost"):
        heading("Rincian biaya per porsi")
        if menu.empty:
            st.info("Pilih periode dengan penjualan untuk melihat biaya per porsi.")
        else:
            menu_names = menu.set_index("menu_id")["menu_name"].to_dict()
            menu_id = st.selectbox("Menu", list(menu_names), format_func=menu_names.get)
            selected = menu.set_index("menu_id").loc[menu_id]
            unit_price = selected["revenue"] / selected["portions"]
            unit_cost = selected["cost"] / selected["portions"]
            if selected["margin"] < 0.25:
                st.warning(f"Margin {percent(selected['margin'])} berada di bawah target 25%.")
            table(pd.DataFrame({
                "Komponen": ["Harga jual rata-rata", "Biaya bahan rata-rata", "Selisih per porsi"],
                "Nilai": [rupiah(unit_price), rupiah(unit_cost), rupiah(unit_price - unit_cost)],
            }), height=150)
            recipe = data["recipes"][data["recipes"]["menu_id"].eq(menu_id)].merge(
                data["ingredients"], on="ingredient_id", validate="many_to_one",
            )
            with st.expander("Rincian bahan resep"):
                table(recipe[["ingredient_name", "grams_per_portion"]].rename(columns={
                    "ingredient_name": "Bahan", "grams_per_portion": "Gram per porsi",
                }), height=210)
    st.caption("Margin bahan hanya memperhitungkan omzet dan biaya bahan terjual.")

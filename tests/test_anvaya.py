"""Reproducible checks for the dashboard and synthetic dataset."""

from datetime import date, time
import unittest

import pandas as pd

from data.generate_dataset import clean_transactions
from design.measure import load_data as validate_relations, measure
from src.charts import branch_map, material_scatter, order_flow, prep_histogram, review_terms, stations, word_cloud
from src.data import ROOT, Scope, load_data, select
from src.metrics import hourly_occupancy, insight_rules, menu_performance, recent_stock, summarize, table_snapshot


FIRST = date(2026, 10, 1)
LAST = date(2026, 10, 28)


class DashboardEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clean = validate_relations()
        cls.app_data = load_data()
        cls.selection = select(cls.app_data, Scope(FIRST, LAST))

    def test_raw_clean_reproduction(self):
        """TP-01. Pembersihan ulang cocok dengan dua CSV transaksi dan log."""
        data = ROOT / "data"
        raw_orders = pd.read_csv(data / "raw/orders.csv", dtype={"party_size": "Int64", "prep_minutes": "Int64"})
        raw_items = pd.read_csv(data / "raw/order_items.csv", dtype={"unit_price_idr": str})
        orders, items, audit = clean_transactions(raw_orders, raw_items)
        pd.testing.assert_frame_equal(orders, pd.read_csv(data / "clean/orders.csv", parse_dates=["ordered_at"]), check_dtype=False)
        pd.testing.assert_frame_equal(items, self.clean["order_items"], check_dtype=False)
        pd.testing.assert_frame_equal(audit, pd.read_csv(data / "cleaning_log.csv"))
        self.assertEqual((len(raw_orders), len(orders), len(raw_items), len(items)), (2135, 2125, 7893, 7880))
        self.assertEqual((audit["before_count"].sum(), audit["after_count"].sum()), (74, 0))

    def test_relations_and_reconciliation(self):
        """TP-02. Integritas sembilan tabel, omzet, biaya, dan neraca stok."""
        checked = measure(self.clean)
        self.assertEqual(len(checked["tables"]), 9)
        self.assertEqual(checked["period"]["days"], 28)
        self.assertEqual(checked["kpis"]["revenue_idr"], 206_751_000)

    def test_global_kpis(self):
        """TA-01. Ringkasan semua tanggal, cabang, dan kategori."""
        kpi = summarize(self.selection)
        self.assertEqual((kpi["orders"], kpi["completed"], kpi["cancelled"]), (2125, 2056, 69))
        self.assertEqual((kpi["revenue"], kpi["cost"]), (206_751_000, 92_664_701))
        self.assertAlmostEqual(kpi["avg_prep"], 23.89, places=2)
        self.assertAlmostEqual(100 * kpi["late_rate"], 37.79, places=2)
        self.assertAlmostEqual(100 * kpi["occupancy"], 15.90, places=2)
        self.assertAlmostEqual(100 * kpi["margin"], 55.18, places=2)
        self.assertAlmostEqual(kpi["waste_kg"], 51.904, places=3)

    def test_date_branch_category(self):
        """TA-02. Kombinasi tiga filter dengan rekonsiliasi dari CSV."""
        start, end = date(2026, 10, 24), date(2026, 10, 25)
        scope = Scope(start, end, "CBG-01", "Minuman")
        data = self.clean
        order_ids = data["orders"].loc[
            data["orders"]["branch_id"].eq("CBG-01") & data["orders"]["order_date"].between(str(start), str(end)), "order_id"
        ]
        menu_ids = data["menu"].loc[data["menu"]["category"].eq("Minuman"), "menu_id"]
        expected = data["order_items"].loc[
            data["order_items"]["order_id"].isin(order_ids) & data["order_items"]["menu_id"].isin(menu_ids)
        ]
        result = summarize(select(self.app_data, scope))
        baseline = (expected["order_id"].nunique(), expected["line_revenue_idr"].sum())
        self.assertEqual(baseline, (68, 1_326_000))
        self.assertEqual((result["orders"], result["revenue"]), baseline)
        operational = summarize(select(self.app_data, Scope(start, end, "CBG-01")))
        self.assertEqual((result["occupancy"], result["waste_kg"]), (operational["occupancy"], operational["waste_kg"]))

    def test_tables_and_hourly_peak(self):
        """TA-03. Cabang Pusat, 24 Oktober 2026 pukul 12.30 WIB."""
        day = date(2026, 10, 24)
        rooms = table_snapshot(self.selection, "CBG-01", day, time(12, 30))
        busy = rooms.loc[rooms["occupied"], "table_label"].tolist()
        self.assertEqual(len(rooms), 10)
        self.assertEqual(busy, ["T04", "T05", "T06", "T10"])
        self.assertEqual((~rooms["occupied"]).sum(), 6)
        hourly = hourly_occupancy(self.selection, "CBG-01", day)
        peak = hourly.loc[hourly["okupansi"].idxmax()]
        self.assertEqual(peak["jam"], "12:00")
        self.assertAlmostEqual(peak["okupansi"] * 100, 43.33, places=2)

    def test_automatic_insights(self):
        """TA-04. Peringatan keterlambatan, margin, stok, dan limbah."""
        rules = insight_rules(self.selection)
        self.assertEqual([rule[1] for rule in rules], [3, 1, 16, 16])
        self.assertIn("Cabang Pesisir · 58,07%", rules[0][2])
        self.assertIn("Nasi Rendang Sapi · 16,79%", rules[1][2])
        self.assertEqual(len(recent_stock(self.selection.inventory)), 48)

    def test_review_and_top_menu(self):
        """TA-05. Rating, menu terlaris, dan jam pemesanan."""
        self.assertEqual(len(self.selection.reviews), 672)
        self.assertAlmostEqual(self.selection.reviews["rating"].mean(), 3.54, places=2)
        best = menu_performance(self.selection.sold).nlargest(1, "portions").iloc[0]
        self.assertEqual((best["menu_name"], best["portions"]), ("Es Teh Manis", 1961))
        counts = self.selection.orders.groupby("hour").size()
        self.assertEqual((counts.idxmax(), counts.max()), (12, 440))

    def test_no_matching_transactions(self):
        """TA-06. Cakupan kosong tetap menghasilkan struktur KPI yang stabil."""
        chosen = select(self.app_data, Scope(FIRST, LAST, category="Kategori tanpa data"))
        kpi = summarize(chosen)
        self.assertEqual((kpi["orders"], kpi["revenue"], kpi["cost"]), (0, 0, 0))
        for name in ("avg_prep", "late_rate", "margin"):
            self.assertTrue(pd.isna(kpi[name]), name)
        self.assertAlmostEqual(kpi["waste_kg"], 51.904, places=3)
        self.assertEqual([rule[4] for rule in insight_rules(chosen)], [False, False, True, True])

    def test_chart_construction(self):
        """TA-07. Konstruksi grafik kualitatif, kuantitatif, dan geografis."""
        selected = self.selection
        self.assertEqual(len(order_flow(selected.orders).data), 1)
        self.assertEqual(len(word_cloud(review_terms(selected.reviews)).data), 1)
        self.assertGreater(len(stations(selected.sold).data), 0)
        self.assertGreater(len(material_scatter(selected.inventory).data), 0)
        offline = branch_map(selected.branches, selected.sold)
        coast, markers = offline.data
        self.assertEqual((coast.type, coast.fill, markers.type), ("scatter", "toself", "scatter"))
        self.assertEqual(list(markers.x), selected.branches["longitude"].tolist())
        self.assertEqual(list(markers.y), selected.branches["latitude"].tolist())
        self.assertEqual(list(markers.customdata), [78_541_000, 68_152_000, 60_058_000])
        north = select(self.app_data, Scope(FIRST, LAST, branch="CBG-03"))
        north_marker = branch_map(north.branches, north.sold).data[-1]
        self.assertEqual((list(north_marker.text), list(north_marker.customdata)), (["Cabang Utara"], [60_058_000]))
        online = branch_map(selected.branches, selected.sold, True)
        self.assertEqual(len(online.data[0].lat), 3)
        figure = prep_histogram(selected.completed)
        self.assertEqual(figure.axes[0].get_xlabel(), "Waktu persiapan (menit)")


if __name__ == "__main__":
    unittest.main()

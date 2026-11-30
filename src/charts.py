"""Shared chart style and visualizations for Anvaya Restaurant."""

from collections import Counter
import json
from pathlib import Path
import re

from matplotlib.figure import Figure
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns


INK = "#223830"
MUTED = "#52685E"
FOREST = "#385E4B"
SAGE = "#789681"
MINT = "#E2EEE3"
AMBER = "#AA7944"
GRID = "#DFE9E0"
PALETTE = [FOREST, "#789681", "#A6BDA9", "#BB905F", "#577268"]
PADANG_LAND = Path(__file__).resolve().parents[1] / "assets" / "padang-land.json"


def styled(fig, y=None, x=None):
    fig.update_layout(
        height=240, margin=dict(l=8, r=12, t=12, b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", color=INK, size=12),
        legend=dict(orientation="h", y=1.06, x=0), hoverlabel=dict(bgcolor="white", font_color=INK),
        separators=",.",
    )
    fig.update_xaxes(title=x, showgrid=False, automargin=True, tickfont_color=MUTED, zeroline=False)
    fig.update_yaxes(title=y, gridcolor=GRID, automargin=True, tickfont_color=MUTED, zeroline=False)
    return fig


def revenue_trend(sold, start, end):
    calendar = pd.date_range(start, end)
    daily = sold.groupby("order_date")["line_revenue_idr"].sum().reindex(calendar, fill_value=0)
    fig = go.Figure(go.Scatter(
        x=daily.index, y=daily / 1_000_000, mode="lines+markers", marker=dict(size=4),
        line=dict(color=FOREST, width=2.5), fill="tozeroy", fillcolor="rgba(120,150,129,0.14)",
        customdata=daily, hovertemplate="%{x|%d/%m/%Y}<br>Rp%{customdata:,.0f}<extra></extra>",
    ))
    fig = styled(fig, y="Juta Rp")
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(tickformat="%d/%m")
    return fig


def bars(frame, labels, values, axis, *, horizontal=False, highlight=False, percent_axis=False):
    points = frame[values]
    colors = [FOREST if highlight and pd.notna(value) and value == points.max() else SAGE for value in points]
    tick = ".0%" if percent_axis else ",.0f"
    if horizontal:
        trace = go.Bar(y=frame[labels], x=points, orientation="h", marker=dict(color=colors),
                       hovertemplate=f"%{{y}}<br>%{{x:{tick}}}<extra></extra>")
        fig = styled(go.Figure(trace), x=axis)
        fig.update_yaxes(autorange="reversed", showgrid=False)
        fig.update_xaxes(tickformat=tick, rangemode="tozero", showgrid=True, gridcolor=GRID)
    else:
        trace = go.Bar(x=frame[labels], y=points, marker=dict(color=colors),
                       hovertemplate=f"%{{x}}<br>%{{y:{tick}}}<extra></extra>")
        fig = styled(go.Figure(trace), y=axis)
        fig.update_xaxes(type="category")
        fig.update_yaxes(tickformat=tick, rangemode="tozero")
    return fig


def order_flow(orders):
    labels = ["Masuk", "Disiapkan", "Siap", "Dibayar", "Dibatalkan"]
    completed = int(orders["order_status"].eq("Selesai").sum())
    cancelled = int(orders["order_status"].eq("Dibatalkan").sum())
    fig = go.Figure(go.Sankey(
        arrangement="snap", node=dict(label=labels, color=[FOREST, SAGE, SAGE, FOREST, AMBER],
                                       pad=24, thickness=14, line=dict(width=0)),
        link=dict(source=[0, 1, 2, 0], target=[1, 2, 3, 4],
                  value=[completed, completed, completed, cancelled],
                  color=["rgba(120,150,129,0.35)"] * 3 + ["rgba(170,121,68,0.30)"],
                  hovertemplate="%{source.label} → %{target.label}<br>%{value:,d} pesanan<extra></extra>"),
    ))
    return styled(fig)


def stations(sold):
    data = sold.dropna(subset=["station_minutes"])
    fig = px.box(data, x="station", y="station_minutes", color="station",
                 color_discrete_sequence=PALETTE, points="outliers",
                 labels={"station": "Stasiun", "station_minutes": "Menit"})
    fig.update_layout(showlegend=False)
    return styled(fig, y="Menit")


def prep_histogram(completed):
    figure = Figure(figsize=(7.5, 3.35), facecolor="#FAFCF9", layout="constrained")
    axis = figure.subplots()
    axis.set_facecolor("#FAFCF9")
    sns.histplot(data=completed, x="prep_minutes", bins=18, color=SAGE, ax=axis)
    for i, limit in enumerate(sorted(completed["prep_sla_minutes"].unique())):
        axis.axvline(limit, linestyle="--", color=AMBER, label="Batas persiapan cabang" if i == 0 else None)
    axis.set(xlabel="Waktu persiapan (menit)", ylabel="Pesanan selesai")
    axis.grid(axis="y", color=GRID)
    axis.set_axisbelow(True)
    axis.legend(frameon=False)
    sns.despine(ax=axis)
    return figure


def material_scatter(inventory):
    data = inventory.assign(Pemakaian=inventory["used_g"] / 1000, Limbah=inventory["waste_g"] / 1000)
    fig = px.scatter(data, x="Pemakaian", y="Limbah", color="branch_name",
                     color_discrete_sequence=PALETTE, hover_name="ingredient_name",
                     hover_data={"branch_name": True, "stock_date": "|%d/%m/%Y"})
    fig.update_traces(marker=dict(size=8, opacity=0.72))
    return styled(fig, x="Pemakaian (kg)", y="Limbah (kg)")


def ratings(reviews):
    data = reviews["rating"].value_counts().reindex(range(5, 0, -1), fill_value=0)
    data = pd.DataFrame({"bintang": [f"{n} bintang" for n in data.index], "ulasan": data.values})
    return bars(data, "bintang", "ulasan", "Ulasan", horizontal=True, highlight=True)


STOP_WORDS = {
    "agak", "ada", "akan", "antara", "bagi", "banget", "baru", "butuh", "cukup", "dalam", "dan", "dari",
    "dengan", "jadi", "juga", "kami", "kalau", "karena", "kali", "kasih", "lagi", "lebih", "lain",
    "masih", "saat", "sangat", "satu", "saya", "sudah", "terima", "tidak", "untuk", "yang", "segitu",
}


def review_terms(reviews):
    counts = Counter(
        word for review in reviews["comment"].dropna()
        for word in re.findall(r"[a-z]{4,}", review.lower()) if word not in STOP_WORDS
    )
    return pd.DataFrame(counts.most_common(12), columns=["Kata", "Jumlah kemunculan"])


def word_cloud(terms):
    # Fixed grid keeps labels legible as the frequencies change with filters.
    columns = 3
    num_rows = (len(terms) + columns - 1) // columns
    pos = [(i % columns, -(i // columns)) for i in range(len(terms))]
    frequency = terms["Jumlah kemunculan"]
    max_size = 23
    sizes = (12 + (max_size - 12) * frequency / frequency.max()).tolist()
    fig = go.Figure(go.Scatter(
        x=[x for x, _ in pos], y=[y for _, y in pos], mode="text", text=terms["Kata"],
        textfont=dict(size=sizes, color=[PALETTE[i % 3] for i in range(len(terms))]),
        customdata=frequency, hovertemplate="%{text}<br>%{customdata} kemunculan<extra></extra>",
    ))
    fig = styled(fig)
    fig.update_xaxes(visible=False, range=[-.55, columns - .45], fixedrange=True)
    fig.update_yaxes(visible=False, range=[-num_rows + .45, .55], fixedrange=True)
    return fig


def branch_map(branches, sold, basemap=False):
    revenue = sold.groupby("branch_id")["line_revenue_idr"].sum()
    points = branches.assign(Omzet=branches["branch_id"].map(revenue).fillna(0))
    if basemap:
        fig = px.scatter_map(
            points, lat="latitude", lon="longitude", hover_name="branch_name",
            hover_data={"latitude": ":.4f", "longitude": ":.4f", "Omzet": ":,.0f"},
            zoom=11.2 if len(points) > 1 else 13, height=320, map_style="carto-positron",
        )
        fig.update_traces(marker=dict(size=16, color=FOREST))
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), separators=",.",
                          paper_bgcolor="rgba(0,0,0,0)")
        return fig

    # Use Cartesian SVG traces so the local map needs neither map tiles nor WebGL.
    fig = go.Figure()
    land = json.loads(PADANG_LAND.read_text(encoding="utf-8"))
    for ring in land["rings"]:
        longitude, latitude = zip(*ring)
        fig.add_scatter(x=longitude, y=latitude, mode="lines", fill="toself", fillcolor="#EDF2E8",
                        line=dict(color="#90AFA0", width=1.4), hoverinfo="skip")
    fig.add_scatter(
        x=points["longitude"], y=points["latitude"], mode="markers+text",
        text=points["branch_name"], textposition="middle right", customdata=points["Omzet"],
        marker=dict(size=15, color=FOREST, line=dict(color="white", width=2)),
        hovertemplate="<b>%{text}</b><br>Omzet Rp%{customdata:,.0f}<br>Bujur %{x:.4f}° · Lintang %{y:.4f}°<extra></extra>",
    )
    styled(fig)
    fig.update_layout(height=320, margin=dict(l=0, r=0, t=0, b=0), showlegend=False, plot_bgcolor="#E3EEF1")
    fig.update_xaxes(visible=False, range=[100.255, 100.445])
    fig.update_yaxes(visible=False, range=[-1.025, -.865], scaleanchor="x")
    fig.add_annotation(x=100.295, y=-.977, text="Samudra Hindia", showarrow=False, font=dict(color=MUTED, size=11))
    return fig

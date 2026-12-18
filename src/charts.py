"""Charts for the FX hedge project: outputs/charts/*.png and *.html."""
import json
import sys
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parent))
import port as P  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "charts"
INK, MUTED, GRID = "#1F2430", "#5B6475", "#E3E7EE"
TEAL, ORANGE, RED, LIGHT = "#00798C", "#D9822B", "#B3412E", "#7FB8C2"


def style(fig, title, subtitle=None, h=500, w=1000):
    t = f"<b>{title}</b>" + (f"<br><span style='font-size:13px;color:{MUTED}'>{subtitle}</span>" if subtitle else "")
    fig.update_layout(title=dict(text=t, x=0.01, xanchor="left", y=0.96), font=dict(family="Calibri, Carlito, Arial", size=14, color=INK),
                      paper_bgcolor="white", plot_bgcolor="white", height=h, width=w, margin=dict(l=70, r=30, t=100, b=60))
    fig.update_xaxes(gridcolor=GRID, zerolinecolor="#9AA3B2", linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor="#9AA3B2", linecolor=GRID)
    return fig


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.write_html(OUT / f"{name}.html", include_plotlyjs="cdn")
    fig.write_image(OUT / f"{name}.png", scale=2)


from plotly.subplots import make_subplots  # noqa: E402

NAMES = {"usd": "Dollar", "tes": "TES 10y", "ec": "Ecopetrol", "cib": "Bancolombia", "spy": "SPY", "eem": "EEM", "tlt": "TLT", "gld": "Gold"}
COLS = {"tes": RED, "ec": ORANGE, "cib": TEAL, "spy": MUTED}


def panic_shapes(d, yref="paper"):
    sh, s0 = [], None
    for i, p in enumerate(d["panic"]):
        if p and s0 is None:
            s0 = i
        if (not p or i == len(d["panic"]) - 1) and s0 is not None:
            sh.append(dict(type="rect", xref="x", yref=yref, x0=d["dates"][s0], x1=d["dates"][i], y0=0, y1=1, fillcolor=RED, opacity=0.08, line_width=0))
            s0 = None
    return sh


def history(m, d):
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08, subplot_titles=["Official TRM (pesos per dollar)", "10-year TES zero-coupon yield (%)"])
    fig.add_trace(go.Scatter(x=d["dates"], y=d["fx"], line=dict(color=INK, width=2), showlegend=False), 1, 1)
    fig.add_trace(go.Scatter(x=d["dates"], y=np.array(d["tes_y"]) * 100, line=dict(color=RED, width=2), showlegend=False), 2, 1)
    style(fig, f"The peso peaked at {m['fx_max']:,.0f} per dollar on {m['fx_max_date']} while the 10-year TES yield hit {m['tes_max'] * 100:.1f}%",
          "Daily, December 2021 to December 2026. Sources: Superintendencia Financiera (TRM) and Banco de la República (TES zero-coupon curve)", h=600)
    save(fig, "trm_and_tes")


def rolling(m, d):
    fig = go.Figure([go.Scatter(x=d["dates"], y=d["rolling"][k], mode="lines", line=dict(color=c, width=2), name=NAMES[k]) for k, c in COLS.items()])
    fig.add_hline(y=0, line=dict(color=MUTED, width=1))
    fig.update_layout(shapes=panic_shapes(d) + list(fig.layout.shapes), legend=dict(orientation="h", y=-0.15))
    fig.update_yaxes(title="60-day correlation with the dollar", range=[-1, 1])
    r = m["rolling"]["tes"]
    style(fig, f"The dollar moved against the TES all five years: their 60-day correlation ranged from {r['min']:.2f} to about zero, never positive",
          "Returns in pesos. Red bands: VIX at or above 25. SPY in pesos carries the dollar inside it; Colombian ADRs in pesos barely move with it", h=540)
    save(fig, "rolling_correlation")


def heatmaps(m):
    keys = m["corr"]["keys"]
    lab = [NAMES[k] for k in keys]
    fig = make_subplots(rows=1, cols=2, subplot_titles=[f"Calm (VIX < 25, {m['days'] - m['panic_days']} days)", f"Panic (VIX ≥ 25, {m['panic_days']} days)"], horizontal_spacing=0.12)
    for j, reg in enumerate(("calm", "panic")):
        z = np.array(m["corr"][reg])
        fig.add_trace(go.Heatmap(z=z, x=lab, y=lab, zmin=-1, zmax=1, colorscale=[[0, TEAL], [0.5, "#F6F7F9"], [1, RED]], showscale=j == 1,
                                 text=np.round(z, 2), texttemplate="%{text}", textfont=dict(size=14)), 1, j + 1)
        fig.update_yaxes(autorange="reversed", row=1, col=j + 1)
    cu = m["corr_usd"]
    style(fig, f"In panic the dollar-TES correlation went from {cu['tes']['calm']:.2f} to {cu['tes']['panic']:.2f}, and Bancolombia's from {cu['cib']['calm']:.2f} to {cu['cib']['panic']:.2f}",
          "Correlations of daily returns in pesos", h=560, w=1300)
    save(fig, "correlation_calm_vs_panic")


def joint(m):
    t = m["joint"]["tes"]
    z = np.array(t["joint"]) * 100
    lab = ["Down", "Flat", "Up"]
    fig = go.Figure(go.Heatmap(z=z, x=[f"TES {x}" for x in lab], y=[f"Dollar {x}" for x in lab], colorscale=[[0, "#F6F7F9"], [1, RED]], zmin=0, zmax=20,
                               text=np.round(z, 1), texttemplate="%{text}%", textfont=dict(size=18), colorbar=dict(title="%")))
    fig.update_yaxes(autorange="reversed")
    style(fig, f"When the dollar has an up day, the TES falls {t['p_down_given_usd_up'] * 100:.1f}% of the time; independence would say 33.3%",
          f"Joint probability of the daily moves, each cut at its own terciles (1,179 days). χ² = {t['chi2']:.0f} with 4 df, p < 1e-20. On panic days: {t['p_down_given_usd_up_panic'] * 100:.1f}%", h=520, w=900)
    save(fig, "joint_dollar_tes")


def hedge(m, d):
    hs = np.linspace(0, 1, 101)
    fig = go.Figure()
    for reg, c in (("calm", TEAL), ("panic", RED), ("all", INK)):
        h = m["hedge"][reg]
        sl, su, rho = h["vol_local"], h["vol_usd"], h["corr"]
        v = np.sqrt((1 - hs) ** 2 * sl ** 2 + hs ** 2 * su ** 2 + 2 * hs * (1 - hs) * rho * sl * su) * 100
        fig.add_trace(go.Scatter(x=hs * 100, y=v, mode="lines", line=dict(color=c, width=2.4 if reg == "all" else 2, dash="dot" if reg == "all" else None),
                                 name=f"{reg.capitalize()}: best {h['h'] * 100:.0f}% in dollars, volatility {h['vol_hedged'] * 100:.1f}%"))
        fig.add_trace(go.Scatter(x=[h["h"] * 100], y=[h["vol_hedged"] * 100], mode="markers", marker=dict(color=c, size=11), showlegend=False))
    fig.update_xaxes(title="Share of the portfolio in dollars (%)"); fig.update_yaxes(title="Volatility (% a year)", rangemode="tozero")
    fig.update_layout(legend=dict(x=0.25, y=0.98))
    a = m["hedge"]["all"]
    style(fig, f"Putting {a['h'] * 100:.0f}% in dollars cuts the volatility of a local portfolio by {a['reduction'] * 100:.0f}%",
          "Local basket: 50% TES 10y, 25% Ecopetrol, 25% Bancolombia. h* = (σ_L² − cov)/(σ_L² + σ_USD² − 2cov). The best share barely moves between calm and panic")
    save(fig, "dollar_hedge")


def frontier(m):
    fig = go.Figure()
    f = m["frontier"]
    fig.add_trace(go.Scatter(x=[p[1] * 100 for p in f], y=[p[0] * 100 for p in f], mode="lines+markers", line=dict(color=TEAL, width=2.5), marker=dict(size=5), name="Long-only frontier (all days)"))
    S = np.array(m["cov_annual"]); keys = m["corr"]["keys"]
    for k in ("tes", "cib", "usd", "spy"):
        i = keys.index(k)
        fig.add_trace(go.Scatter(x=[np.sqrt(S[i, i]) * 100], y=[m["mu4"][k] * 100], mode="markers+text", text=[NAMES[k]], textposition="top center", marker=dict(color=ORANGE, size=11), showlegend=False))
    mv = m["minvar"]["all"]
    w = mv["long_only_4"]
    fig.add_trace(go.Scatter(x=[mv["vol_long_only_4"] * 100], y=[sum(w[k] * m["mu4"][k] for k in w) * 100], mode="markers", marker=dict(color=RED, size=16, symbol="star"), name="Minimum variance"))
    fig.update_xaxes(title="Volatility (% a year)"); fig.update_yaxes(title="Mean return 2021-2026 (% a year, in pesos)")
    fig.update_layout(legend=dict(x=0.02, y=0.98))
    style(fig, f"Minimum variance: {w['usd'] * 100:.0f}% dollars, {w['tes'] * 100:.0f}% TES, {w['cib'] * 100:.0f}% Bancolombia, {w['spy'] * 100:.0f}% SPY, at {mv['vol_long_only_4'] * 100:.1f}% volatility",
          "Every long-only mix of four assets in 1-point steps (176,851 portfolios). Means are what happened in these five years, not forecasts")
    save(fig, "frontier")


def surface3d(m, d):
    z = np.array([[np.nan if v is None else v * 100 for v in row] for row in d["surface"]])
    a = np.arange(101)
    fig = go.Figure(go.Surface(x=a, y=a, z=z.T, colorscale=[[0, TEAL], [0.4, "#BFE0E5"], [1, RED]], colorbar=dict(title="Vol %", len=0.6)))
    w = m["surface3"]["min_w"]
    fig.add_trace(go.Scatter3d(x=[w["tes"] * 100], y=[w["usd"] * 100], z=[m["surface3"]["min_vol"] * 100], mode="markers", marker=dict(size=6, color=INK), name="Minimum"))
    fig.update_layout(scene=dict(xaxis_title="TES (%)", yaxis_title="Dollars (%)", zaxis_title="Volatility (% a year)", camera=dict(eye=dict(x=-1.4, y=-1.7, z=0.7))), showlegend=False)
    style(fig, "Volatility of every mix of TES, dollars and Bancolombia",
          f"The rest of 100% is Bancolombia. The floor sits at {w['tes'] * 100:.0f}% TES and {w['usd'] * 100:.0f}% dollars ({m['surface3']['min_vol'] * 100:.1f}% a year); all-Bancolombia is the top corner", h=660, w=1000)
    save(fig, "volatility_surface_3d")


if __name__ == "__main__":
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    d = json.loads((ROOT / "outputs" / "chart_data.json").read_text())
    history(m, d); rolling(m, d); heatmaps(m); joint(m); hedge(m, d); frontier(m); surface3d(m, d)
    print("charts done")

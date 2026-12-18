"""Download five years of daily prices on your own computer (about 20 seconds):

    pip install yfinance pandas
    python src/fetch.py

From Yahoo Finance: the dollar in pesos (COP=X), Ecopetrol's ADR (EC), Bancolombia's ADR (CIB; the Colombia ETF GXG was delisted), US stocks (SPY),
emerging markets (EEM), long US Treasuries (TLT), gold (GLD) and the VIX. Writes data/raw/daily_close.csv.
The official TRM comes from datos.gov.co. The TES curve comes from Banco de la República: save its "Tasa cero cupón pesos" file into data/raw/ (see README).
"""
from pathlib import Path

import json
import urllib.parse
import urllib.request

import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
TICKERS = ["COP=X", "EC", "CIB", "SPY", "EEM", "TLT", "GLD", "^VIX"]

if __name__ == "__main__":
    d = yf.download(TICKERS, start="2021-06-01", end="2026-12-18", auto_adjust=True, progress=False)["Close"]
    out = ROOT / "data" / "raw"
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / "daily_close.csv", float_format="%.6g")
    n = d.notna().sum()
    print("saved daily_close.csv", d.shape, d.index.min().date(), d.index.max().date())
    print(n.to_string())
    # Yahoo's COP=X has misquoted days, so the official TRM (Superintendencia Financiera, datos.gov.co 32sa-8pi3) is used instead
    q = urllib.parse.urlencode({"$select": "valor, vigenciadesde", "$where": "vigenciadesde >= '2021-06-01'", "$order": "vigenciadesde", "$limit": 5000})
    with urllib.request.urlopen("https://www.datos.gov.co/resource/32sa-8pi3.json?" + q, timeout=120) as r:
        rows = json.loads(r.read().decode("utf-8"))
    with open(out / "trm.csv", "w", encoding="utf-8") as h:
        h.write("valid_from,trm\n")
        for x in rows:
            h.write(f"{x['vigenciadesde'][:10]},{x['valor']}\n")
    print("saved trm.csv", len(rows), "rows", rows[0]["vigenciadesde"][:10], "to", rows[-1]["vigenciadesde"][:10])

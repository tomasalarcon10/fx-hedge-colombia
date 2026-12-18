# Pesos or Dollars? Joint Dependence and the Minimum-Variance FX Hedge for a Colombian Portfolio

**What mix of local assets and dollars minimizes the variance of a Colombian investor's portfolio, and how do the correlations change in a panic?** This project measures every return in pesos, using five years of daily data:
- the official exchange rate (TRM);
- the 10-year TES zero-coupon yield from Banco de la República;
- Ecopetrol and Bancolombia (their US-listed ADRs converted to pesos);
- US ETFs: SPY, EEM, TLT and GLD.

It builds three things:
- joint, marginal and conditional probability tables of daily moves;
- the covariance matrix and rolling correlations, in calm and panic;
- the minimum-variance mix and frontier.

Two Spanish Excel workbooks in `excel/` rebuild the tables with COUNTIFS, the covariances, the hedge formula and the minimum-variance weights with MINVERSE.

All numbers come from `outputs/metrics.json`.

![Volatility surface](outputs/charts/volatility_surface_3d.png)

## Answer

**Data.**
- 1,179 trading days, from 20 December 2021 to 11 December 2026, when the TES file ends.
- The dollar went from 4,002 to 3,507 pesos, with a peak of 5,061 on 4 November 2022.
- The 10-year TES yield ranged from 8.3% to 15.4%.
- "Panic" means the VIX closed at or above 25, which happened on 176 days.

1. **The dollar and the TES move in opposite directions, and more so in a panic.**
   - On a day when the dollar is in its top tercile (a peso sell-off), the TES is in its bottom tercile 47.6% of the time. Independence would give 33.3%.
   - The χ² test with 4 degrees of freedom rejects independence (χ² = 111, p ≈ 4×10⁻²³).
   - On panic days the share rises to 59.3%.
   - Their correlation is -0.36 in calm and -0.44 in panic.
   - The 60-day rolling correlation stayed below zero for all five years, reaching as low as -0.62.
2. **Local stocks look independent of the dollar until a panic.**
   - In pesos, Ecopetrol and Bancolombia are barely correlated with the dollar in calm days: 0.08 and 0.03. Neither joint table rejects independence (p = 0.35 and 0.55).
   - In a panic their correlation turns negative: -0.06 and -0.13.
   - On panic days, a dollar up day comes with Bancolombia in its bottom tercile 45.3% of the time, and Ecopetrol 41.9%.
   - Dependence that is invisible on average shows up exactly when it matters.
3. **Dollars are the hedge.**
   - Local basket: 50% TES, 25% Ecopetrol, 25% Bancolombia.
   - The variance-minimizing share in dollars is h* = (σ_L² − cov)/(σ_L² + σ_USD² − 2cov) = 60%.
   - That cuts the basket's volatility by 46%, from 18.0% to 9.8% a year.
   - The best share barely moves with the regime: 60% in calm, 63% in panic. Holding the calm hedge through the panic days gave 11.91% volatility, against 11.87% with the panic-optimal hedge.
4. **The minimum-variance portfolio** uses the four candidates (TES, Bancolombia, dollars, SPY) and checks every long-only mix in 1-point steps.
   - It holds 60% dollars, 33% TES, 7% Bancolombia and 0% SPY, at 8.9% annual volatility.
   - SPY adds nothing because in pesos it already contains the dollar: their correlation is 0.50.
   - The calm-period weights held through the panic days gave 10.38% volatility, almost the same as the panic optimum (10.31%).
   - The structure is stable; only its level of risk rises.
5. **What changes in a panic is the level of risk, not the recipe.** The minimum volatility rises from 8.6% in calm to 10.3% in panic, but the weights move by at most 1 point.

![TRM and TES](outputs/charts/trm_and_tes.png)

![Joint table](outputs/charts/joint_dollar_tes.png)

![Rolling correlation](outputs/charts/rolling_correlation.png)

![Correlation calm vs panic](outputs/charts/correlation_calm_vs_panic.png)

![Dollar hedge](outputs/charts/dollar_hedge.png)

![Frontier](outputs/charts/frontier.png)

## Method

- **Returns in pesos.**
  - Dollar: the TRM, whose value in force on day t+1 is computed from day t's trades, so it serves as day t's close.
  - TES: a constant-maturity 10-year zero-coupon bond priced from the BanRep curve, (1+y_{t−1})¹⁰/(1+y_t)¹⁰ times one day of carry.
  - Dollar assets and ADRs: (1 + r_USD)(1 + r_TRM) − 1.
- **Joint tables.** Each return is cut at its own terciles (Excel's PERCENTILE.INC). Joint probabilities are counts divided by days. Marginals are row and column sums; conditionals are joint divided by marginal. Pearson's χ² tests independence.
- **Minimum variance.**
  - With short sales: w = Σ⁻¹1 / 1ᵀΣ⁻¹1.
  - Long-only: an exhaustive search over every mix in 1-point steps, the same algorithm in Python and the browser.
  - The two-asset hedge uses the closed form above.
- **Data choices.**
  - Yahoo Finance's USD/COP series has misquoted days (±5% one day and back the next), so the official TRM from datos.gov.co is used instead.
  - The Global X Colombia ETF (GXG) has been delisted, so Bancolombia's ADR stands in for local equities.

## Excel workbooks (Spanish, `excel/`)

- **`83_Teoria_Dependencia_Conjunta.xlsx`**, the theory:
  - joint, marginal and conditional probability, independence, covariance, correlation, the variance of a two-asset portfolio and the minimum-variance hedge, with a live example on this project's numbers;
  - a 2x2 table (dollar up or down × TES up or down) with its χ² test;
  - the exam traps: P(A|B) vs P(B|A), zero correlation vs independence, the missing 2ab·cov term, annualizing, sample vs population, correlations in a crisis;
  - a phrase translator and the Spanish functions.
- **`83_Esqueleto_Cobertura_Cambiaria.xlsx`**, the worked model:
  - all daily returns, with a panic switch on the VIX threshold and the 60-day rolling correlation as formulas;
  - the 3x3 joint tables built with COUNTIFS for all days and for panic days, with marginals, conditionals and the χ² test;
  - the covariance and correlation matrices, and the calm vs panic correlations computed with SUMPRODUCT;
  - the hedge formula with a volatility curve, and minimum variance with MINVERSE and MMULT;
  - six exam-style exercises with answers.

## App

`outputs/fx_hedge.html` lets you choose all, calm or panic days, any asset against the dollar, the rolling window, and 2 to 4 portfolio candidates. It recomputes in the browser:
- the joint table and its χ² test;
- the rolling correlation;
- the minimum-variance weights, both long-only and with short sales;
- the long-only frontier.

## Checks

- **`tests/test_port.py` (pytest, 6 tests):**
  - the joint tables and the χ² test, on independent and on dependent data;
  - minimum variance, closed form and grid;
  - the hedge ratio as the two-asset minimum;
  - the rolling correlation;
  - the recalculated Excel workbook matches Python;
  - the README's numbers match `metrics.json`.
- **`tests/parity_test.js` (Node and Playwright).** The JavaScript twin (`app/port.js`) reproduces Python on 12 cases (regimes × asset sets): the same long-only weights, with a largest gap of 7e-16 in volatilities, joint tables and correlations. The page shows the same minimum volatility.

## Limitations

- **Past means.** The frontier's means are what happened in 2021-2026, when Bancolombia gained 34% a year in pesos. They are not forecasts, which is why the project focuses on minimum variance.
- **ADR timing.** The ADRs close in New York and the TRM is set in Bogotá. Daily timing differences add noise to the correlations.
- **TES proxy.** The TES return is a constant-maturity zero coupon computed from the curve, not a traded bond's price.

## Development process and use of AI

I chose the question, the assets and the panic definition, and decided what the workbooks should drill for the course's exams. I built the project with Claude (Anthropic) as a coding assistant. It helped write the data loading, the probability tables, the covariance and optimization code, the browser twin, the workbooks, the charts and this README. I downloaded the data on my own computer. Every number here is produced by the code and checked by the tests.

## Run

```bash
pip install -r requirements.txt
python src/fetch.py       # Yahoo Finance prices and the official TRM into data/raw/
# save Banco de la República's "Tasa cero cupón pesos" file as data/raw/tes_zero_coupon.xlsx:
# suameca.banrep.gov.co/estadisticas-economicas/informacionSerie/640001/deuda_publica_tasas_cero_cupon_tes
python src/run.py         # outputs/metrics.json and the app
python src/excel.py       # excel/*.xlsx
python src/charts.py
pytest -q
```

## Sources

- Banco de la República, TES zero-coupon curve (Nelson-Siegel), pesos, 1, 5 and 10 years: suameca.banrep.gov.co, series 640001.
- Superintendencia Financiera de Colombia, Tasa de Cambio Representativa del Mercado (TRM): datos.gov.co dataset 32sa-8pi3.
- Yahoo Finance, through the `yfinance` package: EC, CIB, SPY, EEM, TLT, GLD, ^VIX.
- Markowitz, H. (1952). Portfolio selection. *Journal of Finance*, 7(1), 77-91.

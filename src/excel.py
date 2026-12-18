"""Build the two Excel workbooks (Spanish) from outputs/:
excel/83_Teoria_Dependencia_Conjunta.xlsx   - probabilidad conjunta, marginal y condicional, independencia, covarianza, correlación, varianza de un portafolio; trampas, traductor y funciones
excel/83_Esqueleto_Cobertura_Cambiaria.xlsx - datos diarios en pesos, tablas conjuntas con CONTAR.SI.CONJUNTO, covarianzas, correlación móvil, cobertura con dólares, mínima varianza con MINVERSA y ejercicios
Formulas are stored in Excel's internal (English) form; Excel in Spanish shows them as CONTAR.SI.CONJUNTO, COEF.DE.CORREL, etc., with ';'.
"""
import datetime
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
XL = ROOT / "excel"
F = "Arial"
BLUE, BLACK, GREEN, WHITE = "0000FF", "000000", "008000", "FFFFFF"
YELLOW = PatternFill("solid", fgColor="FFFF00")
HEAD = PatternFill("solid", fgColor="1F2430")
SOFT = PatternFill("solid", fgColor="EEF4F6")
THIN = Border(bottom=Side(style="thin", color="D0D5DD"))
SRC = "Fuentes: TRM (Superfinanciera, datos.gov.co), curva cero cupón TES (Banco de la República), Yahoo Finance; dic 2021 - dic 2026, retornos en pesos."


def font(cell, color=BLACK, bold=False, size=10, italic=False):
    cell.font = Font(name=F, color=color, bold=bold, size=size, italic=italic)


def title(ws, text, sub=None):
    ws["A1"] = text
    font(ws["A1"], bold=True, size=14)
    if sub:
        ws["A2"] = sub
        font(ws["A2"], color="5B6475", italic=True)


def header(ws, row, labels, col=1):
    for j, t in enumerate(labels):
        c = ws.cell(row=row, column=col + j, value=t)
        c.fill = HEAD
        font(c, WHITE, bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="center")


def put(ws, ref, v, color=BLACK, fmt=None, bold=False, fill=None, wrap=False):
    c = ws[ref]
    c.value = v
    font(c, color, bold)
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if wrap:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    return c


def widths(ws, w):
    for i, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(i)].width = x


def rows(ws, start, data, wrap=True, fmts=None):
    for i, r in enumerate(data):
        for j, v in enumerate(r):
            c = ws.cell(row=start + i, column=1 + j, value=v)
            font(c)
            c.alignment = Alignment(wrap_text=wrap, vertical="top")
            c.border = THIN
            if fmts and fmts[j]:
                c.number_format = fmts[j]


from openpyxl.chart import LineChart, Reference  # noqa: E402

GRAY = PatternFill("solid", fgColor="F1F2F4")
KEYS = ["usd", "tes", "ec", "cib", "spy"]
NAMES = {"usd": "Dólar (TRM)", "tes": "TES 10 años", "ec": "Ecopetrol", "cib": "Bancolombia", "spy": "S&P 500 (SPY)"}


def teoria(m):
    wb = Workbook()
    ws = wb.active
    ws.title = "Mapa"
    title(ws, "Proyecto 83 · Dependencia conjunta y cobertura cambiaria: teoría masticada", "Probabilidad y Estadística (IIND2106) · Bloque 2-3: distribuciones conjuntas, covarianza y correlación")
    rows(ws, 4, [
        ["Hoja", "Qué hay"],
        ["Conceptos", "Probabilidad conjunta, marginal y condicional; independencia; covarianza y correlación; varianza de aX + bY; cobertura de mínima varianza. Ejemplo vivo."],
        ["Tabla_2x2", "Una tabla conjunta de 2x2 (dólar sube/baja vs TES sube/baja) para practicar marginales, condicionales e independencia."],
        ["Trampas", "P(A|B) vs P(B|A), correlación vs covarianza, independencia vs correlación cero, varianza del portafolio sin el término 2ab·cov, unidades."],
        ["Traductor", "Frases del enunciado → qué calcular → fórmula en Excel."],
        ["Excel_ES", "CONTAR.SI.CONJUNTO, COVARIANZA.M, COEF.DE.CORREL, MMULT, MINVERSA, PERCENTIL.INC, DISTR.CHICUAD.CD."],
        ["Cómo se evalúa", "Parciales en computador (opción múltiple e insertar valor) con Excel en español, Wolfram, GeoGebra y hoja de fórmulas. Redondea solo al final."],
    ])
    for c in ws[4]:
        c.fill = HEAD
        font(c, WHITE, bold=True)
    widths(ws, [18, 110])

    h = m["hedge"]["all"]
    ws = wb.create_sheet("Conceptos")
    title(ws, "Conceptos con ejemplo vivo", "Celdas azules = datos reales (anualizados). " + SRC)
    inp = (("σ_L: volatilidad de la canasta local", round(h["vol_local"], 4)), ("σ_U: volatilidad del dólar", round(h["vol_usd"], 4)),
           ("ρ: correlación canasta-dólar", round(h["corr"], 4)), ("h: % en dólares a evaluar", 0.5))
    for i, (lab, v) in enumerate(inp):
        put(ws, f"A{4 + i}", lab)
        put(ws, f"B{4 + i}", v, BLUE, "0.00%" if i != 2 else "0.000", fill=YELLOW)
    header(ws, 9, ["Concepto", "Qué es", "Fórmula", "En Excel (español)", "Resultado"])
    data = [
        ["Probabilidad conjunta", "Que pasen dos cosas el mismo día.", "P(A ∩ B) = casos con A y B / total", "Escribe: =CONTAR.SI.CONJUNTO(rA;\"A\";rB;\"B\")/n", "=\"ver Esqueleto\""],
        ["Marginal", "Sumar la fila o la columna de la tabla conjunta.", "P(A) = Σ_b P(A ∩ b)", "Escribe: =SUMA(fila)", "=\"ver Tabla_2x2\""],
        ["Condicional", "Probabilidad de B sabiendo que pasó A.", "P(B | A) = P(A ∩ B) / P(A)", "Escribe: =conjunta/marginal", "=\"ver Tabla_2x2\""],
        ["Independencia", "Saber A no cambia la probabilidad de B.", "P(A ∩ B) = P(A)·P(B)", "Escribe: =P(A)*P(B)", "=\"ver Tabla_2x2\""],
        ["Covarianza", "Cuánto se mueven juntos (en unidades al cuadrado).", "Cov = σ_L·σ_U·ρ", "Escribe: =COVARIANZA.M(rX;rY)", "=B4*B5*B6"],
        ["Correlación", "Covarianza sin unidades, entre −1 y 1.", "ρ = Cov / (σ_L σ_U)", "Escribe: =COEF.DE.CORREL(rX;rY)", "=E14/(B4*B5)"],
        ["Varianza de un portafolio", "(1−h) en local y h en dólares.", "σ² = (1−h)²σ_L² + h²σ_U² + 2h(1−h)Cov", "Escribe: =(1-h)^2*σL^2+h^2*σU^2+2*h*(1-h)*cov", "=(1-B7)^2*B4^2+B7^2*B5^2+2*B7*(1-B7)*E14"],
        ["Volatilidad del portafolio", "Raíz de la varianza.", "σ_p = √σ²", "Escribe: =RAIZ(varianza)", "=SQRT(E16)"],
        ["Cobertura de mínima varianza", "El % en dólares que hace mínima la varianza (derivar e igualar a 0).", "h* = (σ_L² − Cov)/(σ_L² + σ_U² − 2Cov)", "Escribe: =(σL^2-cov)/(σL^2+σU^2-2*cov)", "=(B4^2-E14)/(B4^2+B5^2-2*E14)"],
        ["Volatilidad mínima", "La de h*.", "σ_p(h*)", "Escribe: la misma fórmula con h*", "=SQRT((1-E18)^2*B4^2+E18^2*B5^2+2*E18*(1-E18)*E14)"],
        ["Reducción del riesgo", "Cuánto baja la volatilidad frente a quedarse 100% local.", "1 − σ_p(h*)/σ_L", "Escribe: =1-σmin/σL", "=1-E19/B4"],
        ["Mínima varianza con n activos", "Pesos sin restricción de signo.", "w = Σ⁻¹1 / 1ᵀΣ⁻¹1", "Escribe: =MMULT(MINVERSA(Σ);unos)/SUMA(...)", "=\"ver Esqueleto\""],
    ]
    for i, r in enumerate(data):
        rr = 10 + i
        for j, v in enumerate(r):
            c = ws.cell(row=rr, column=1 + j, value=v)
            font(c, bold=(j == 0))
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = THIN
        ws.cell(row=rr, column=5).number_format = "0.0000"
    for r in (17, 18, 19, 20):
        ws[f"E{r}"].number_format = "0.00%"
    widths(ws, [28, 46, 40, 50, 14])

    ws = wb.create_sheet("Tabla_2x2")
    title(ws, "Tabla conjunta 2x2: el dólar y el TES el mismo día", "Días de 2021-2026 (sin cambios contados como 'baja'). Cambia los conteos y todo se recalcula")
    t = m["count2x2"]
    header(ws, 4, ["", "TES baja", "TES sube", "Total"])
    for i, lab in enumerate(["Dólar baja", "Dólar sube"]):
        r = 5 + i
        put(ws, f"A{r}", lab, bold=True)
        put(ws, f"B{r}", t[i][0], BLUE)
        put(ws, f"C{r}", t[i][1], BLUE)
        put(ws, f"D{r}", f"=B{r}+C{r}")
    put(ws, "A7", "Total", bold=True)
    for col in "BCD":
        put(ws, f"{col}7", f"={col}5+{col}6")
    header(ws, 9, ["Probabilidad conjunta", "TES baja", "TES sube", "Marginal dólar"])
    for i in range(2):
        r = 10 + i
        put(ws, f"A{r}", ["Dólar baja", "Dólar sube"][i], bold=True)
        put(ws, f"B{r}", f"=B{5 + i}/$D$7", fmt="0.0%")
        put(ws, f"C{r}", f"=C{5 + i}/$D$7", fmt="0.0%")
        put(ws, f"D{r}", f"=B{r}+C{r}", fmt="0.0%")
    put(ws, "A12", "Marginal TES", bold=True)
    for col in "BCD":
        put(ws, f"{col}12", f"={col}10+{col}11", fmt="0.0%")
    rows_ = [("P(TES baja | dólar sube) = P(sube ∩ baja)/P(sube)", "=B11/D11"), ("P(TES baja | dólar baja)", "=B10/D10"), ("P(TES baja) marginal", "=B12"),
             ("P(dólar sube | TES baja) (¡no es lo mismo!)", "=B11/B12"), ("Si fueran independientes: P(dólar sube)·P(TES baja)", "=D11*B12"),
             ("Observado: P(dólar sube ∩ TES baja)", "=B11"), ("χ² de independencia (1 gl)", "=D7*((B10-D10*B12)^2/(D10*B12)+(C10-D10*C12)^2/(D10*C12)+(B11-D11*B12)^2/(D11*B12)+(C11-D11*C12)^2/(D11*C12))"),
             ("Valor p = DISTR.CHICUAD.CD(χ²; 1)", "=_xlfn.CHISQ.DIST.RT(B20,1)")]
    for i, (lab, f) in enumerate(rows_):
        put(ws, f"A{14 + i}", lab)
        put(ws, f"B{14 + i}", f, fmt="0.0%" if i < 6 else ("0.00" if i == 6 else "0.00E+00"), bold=i in (0, 3))
    widths(ws, [54, 14, 14, 16])

    ws = wb.create_sheet("Trampas")
    title(ws, "Trampas de enunciado y cómo no caer", "Las que más aparecen en distribuciones conjuntas y covarianza")
    header(ws, 4, ["Trampa", "Cómo aparece", "Cómo detectarla", "Ejemplo", "Resultado"])
    rows(ws, 5, [
        ["P(A|B) vs P(B|A)", "\"probabilidad de que el TES caiga si sube el dólar\".", "El \"si\" o \"dado que\" va en el denominador: P(TES cae ∩ dólar sube)/P(dólar sube).", "0,16/0,333", "=0.16/0.333"],
        ["Independencia ≠ correlación cero", "\"cov = 0, entonces independientes\".", "Cov = 0 solo dice que no hay relación LINEAL. Independencia exige P(A∩B) = P(A)P(B) para todo.", "X = Z, Y = Z², cov", "=0"],
        ["Falta el término 2ab·cov", "Varianza de un portafolio.", "Var(aX+bY) = a²Var X + b²Var Y + 2ab·Cov. Sin él solo vale si son independientes.", "a = b = 0,5; σ = 20%; ρ = −0,4", "=SQRT(0.25*0.04+0.25*0.04+2*0.25*(-0.4)*0.04)"],
        ["Covarianza con unidades", "Comparar covarianzas de activos distintos.", "Compara correlaciones, no covarianzas.", "cov/(σx σy)", "=0.0012/(0.2*0.15)"],
        ["Anualizar", "Volatilidad diaria a anual.", "σ_anual = σ_diaria·√252; la varianza se multiplica por 252, no por √252.", "σ diaria 1%", "=0.01*SQRT(252)"],
        ["Muestral vs poblacional", "COVARIANZA.P vs COVARIANZA.M.", "Con datos de una muestra usa .M (divide por n − 1).", "n = 1.000: razón", "=1000/999"],
        ["Correlación en crisis", "\"la correlación histórica es −0,36\".", "En pánico cambia: aquí el dólar-TES pasó a −0,44 y el dólar-Bancolombia de +0,03 a −0,13.", "Diferencia", "=-0.44-(-0.36)"],
    ], fmts=[None, None, None, None, "0.0000"])
    widths(ws, [28, 32, 58, 28, 14])

    ws = wb.create_sheet("Traductor")
    title(ws, "Traductor de palabras", "Del enunciado al cálculo")
    header(ws, 4, ["Frase en el enunciado", "Qué es", "En Excel (español)"])
    rows(ws, 5, [
        ["\"el mismo día ocurre A y B\"", "Conjunta P(A ∩ B)", "CONTAR.SI.CONJUNTO(...)/n"],
        ["\"sin importar lo que haga B\"", "Marginal P(A)", "SUMA de la fila"],
        ["\"dado que\", \"si\", \"cuando\"", "Condicional", "conjunta / marginal de la condición"],
        ["\"¿son independientes?\"", "¿P(A∩B) = P(A)P(B)?, prueba χ²", "DISTR.CHICUAD.CD(χ²; (f−1)(c−1))"],
        ["\"se mueven juntos\", \"en la misma dirección\"", "Covarianza / correlación positiva", "COVARIANZA.M ; COEF.DE.CORREL"],
        ["\"cobertura\", \"minimizar la varianza\"", "h* = (σ_L² − cov)/(σ_L² + σ_U² − 2cov)", "fórmula directa"],
        ["\"en los últimos 60 días\"", "Correlación móvil", "COEF.DE.CORREL(rango de 60 filas)"],
    ])
    widths(ws, [44, 44, 44])

    ws = wb.create_sheet("Excel_ES")
    title(ws, "Funciones de Excel en español para este tema", "Separador ';'")
    header(ws, 4, ["Función (español)", "Sintaxis", "Qué devuelve", "Ejemplo", "Resultado"])
    rows(ws, 5, [
        ["CONTAR.SI.CONJUNTO", "CONTAR.SI.CONJUNTO(rango1; crit1; rango2; crit2)", "Casos que cumplen todo a la vez", "—", "—"],
        ["PERCENTIL.INC", "PERCENTIL.INC(rango; k)", "Cortes de terciles (k = 1/3, 2/3)", "—", "—"],
        ["COVARIANZA.M", "COVARIANZA.M(rX; rY)", "Covarianza muestral", "—", "—"],
        ["COEF.DE.CORREL", "COEF.DE.CORREL(rX; rY)", "Correlación de Pearson", "—", "—"],
        ["MINVERSA", "MINVERSA(matriz)", "Inversa de la matriz de covarianzas", "MINVERSA({2;1|1;2})", "=INDEX(MINVERSE({2,1;1,2}),1,1)"],
        ["MMULT", "MMULT(A; B)", "Producto de matrices (w = Σ⁻¹1)", "—", "—"],
        ["SUMAPRODUCTO", "SUMAPRODUCTO(r1; r2; …)", "Covarianzas condicionadas a un régimen", "SUMAPRODUCTO({1;2};{3;4})", "=SUMPRODUCT({1;2},{3;4})"],
        ["DISTR.CHICUAD.CD", "DISTR.CHICUAD.CD(x; gl)", "Valor p de independencia", "DISTR.CHICUAD.CD(9,49;4)", "=_xlfn.CHISQ.DIST.RT(9.49,4)"],
    ], fmts=[None, None, None, None, "0.0000"])
    widths(ws, [22, 46, 40, 28, 14])
    for s in wb.worksheets:
        s.sheet_view.showGridLines = False
    return wb


def esqueleto(m, a):
    import numpy as np
    wb = Workbook()
    ws = wb.active
    ws.title = "Leeme"
    title(ws, "Proyecto 83 · Esqueleto: ¿cuántos dólares en un portafolio colombiano?", "Fórmulas nativas; cambia los datos o el umbral de pánico y todo se recalcula.")
    rows(ws, 4, [
        ["Convención", "Significado"],
        ["Texto azul", "Dato (retornos diarios en pesos)"],
        ["Texto negro", "Fórmula"],
        ["Texto verde", "Viene de otra hoja"],
        ["Fondo amarillo", "Celda para experimentar (umbral del VIX, pesos de la canasta)"],
        ["Hojas", "Datos → Conjunta → Covarianzas → Cobertura → Minima_varianza → Ejercicios"],
        ["Fuente", SRC + " Activos en dólares convertidos a pesos con la TRM: (1 + r_USD)(1 + r_TRM) − 1."],
    ])
    for c in ws[4]:
        c.fill = HEAD
        font(c, WHITE, bold=True)
    font(ws["B5"], BLUE)
    font(ws["B7"], GREEN)
    ws["B8"].fill = YELLOW
    widths(ws, [18, 110])

    ws = wb.create_sheet("Datos")
    title(ws, "Retornos diarios en pesos", SRC)
    put(ws, "J3", "Umbral de pánico (VIX)")
    put(ws, "K3", m["vix_panic"], BLUE, fill=YELLOW)
    put(ws, "J4", "Pesos canasta local: TES / Ecopetrol / Bancolombia")
    for j, k in enumerate(["tes", "ec", "cib"]):
        put(ws, f"{'KLM'[j]}4", m["basket"][k], BLUE, "0%", fill=YELLOW)
    header(ws, 6, ["Fecha"] + [NAMES[k] for k in KEYS] + ["VIX", "Pánico (1/0)", "Canasta local", "Correl. 60 días dólar-TES"])
    ki = [a["keys"].index(k) for k in KEYS]
    n = len(a["dates"])
    R0 = 7
    for i in range(n):
        r = R0 + i
        put(ws, f"A{r}", datetime.date.fromisoformat(a["dates"][i]), BLUE, "yyyy-mm-dd")
        for j, kk in enumerate(ki):
            put(ws, f"{get_column_letter(2 + j)}{r}", a["R"][i][kk], BLUE, "0.00%")
        put(ws, f"G{r}", a["vix"][i], BLUE, "0.0")
        put(ws, f"H{r}", f"=IF(G{r}>=$K$3,1,0)")
        put(ws, f"I{r}", f"=$K$4*C{r}+$L$4*D{r}+$M$4*E{r}", fmt="0.00%")
        if i >= 59:
            put(ws, f"J{r}", f"=CORREL(B{r - 59}:B{r},C{r - 59}:C{r})", fmt="0.00")
    L = R0 + n - 1
    widths(ws, [11, 10, 10, 10, 11, 10, 7, 9, 11, 14, 8, 8, 8])
    ws.freeze_panes = "B7"
    ch = LineChart()
    ch.title = "Correlación móvil (60 días) dólar-TES"
    ch.height, ch.width = 8, 18
    ch.add_data(Reference(ws, min_col=10, min_row=6, max_row=L), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=R0, max_row=L))
    ch.x_axis.number_format = "yyyy"
    ws.add_chart(ch, "O6")
    rng = lambda col: f"Datos!${col}${R0}:${col}${L}"  # noqa: E731

    ws = wb.create_sheet("Conjunta")
    title(ws, "Tablas de probabilidad conjunta, marginal y condicional", "Cada retorno se clasifica en Baja / Plana / Sube según sus terciles (PERCENTIL.INC)")
    put(ws, "A4", "Activo frente al dólar: TES 10 años (columna C de Datos)", bold=True)
    put(ws, "A5", "Corte bajo dólar (1/3)")
    put(ws, "B5", f"=_xlfn.PERCENTILE.INC({rng('B')},1/3)", fmt="0.000%")
    put(ws, "A6", "Corte alto dólar (2/3)")
    put(ws, "B6", f"=_xlfn.PERCENTILE.INC({rng('B')},2/3)", fmt="0.000%")
    put(ws, "C5", "Corte bajo TES")
    put(ws, "D5", f"=_xlfn.PERCENTILE.INC({rng('C')},1/3)", fmt="0.000%")
    put(ws, "C6", "Corte alto TES")
    put(ws, "D6", f"=_xlfn.PERCENTILE.INC({rng('C')},2/3)", fmt="0.000%")
    put(ws, "A7", "n (días)")
    put(ws, "B7", f"=COUNT({rng('B')})")
    put(ws, "C7", "n pánico")
    put(ws, "D7", f"=SUM({rng('H')})")
    crit_u = [(f"\"<=\"&$B$5", None), (f"\">\"&$B$5", f"\"<=\"&$B$6"), (f"\">\"&$B$6", None)]
    crit_t = [(f"\"<=\"&$D$5", None), (f"\">\"&$D$5", f"\"<=\"&$D$6"), (f"\">\"&$D$6", None)]

    def cnt(i, j, extra=""):
        parts = [rng("B"), crit_u[i][0]]
        if crit_u[i][1]:
            parts += [rng("B"), crit_u[i][1]]
        parts += [rng("C"), crit_t[j][0]]
        if crit_t[j][1]:
            parts += [rng("C"), crit_t[j][1]]
        if extra:
            parts += [rng("H"), extra]
        return "COUNTIFS(" + ",".join(parts) + ")"

    lab = ["Baja", "Plana", "Sube"]
    for blk, (top, extra, nref, ttl) in enumerate(((9, "", "$B$7", "Todos los días"), (17, "1", "$D$7", "Solo días de pánico (VIX ≥ umbral), con los cortes de todos los días"))):
        put(ws, f"A{top}", ttl, bold=True, fill=SOFT)
        header(ws, top + 1, ["Dólar \\ TES", "TES baja", "TES plana", "TES sube", "Marginal dólar", "P(TES baja | dólar)"])
        for i in range(3):
            r = top + 2 + i
            put(ws, f"A{r}", f"Dólar {lab[i].lower()}", bold=True)
            for j in range(3):
                put(ws, f"{'BCD'[j]}{r}", f"={cnt(i, j, extra)}/{nref}", fmt="0.0%")
            put(ws, f"E{r}", f"=SUM(B{r}:D{r})", fmt="0.0%")
            put(ws, f"F{r}", f"=B{r}/E{r}", fmt="0.0%", bold=i == 2)
        r = top + 5
        put(ws, f"A{r}", "Marginal TES", bold=True)
        for col in "BCDE":
            put(ws, f"{col}{r}", f"=SUM({col}{top + 2}:{col}{top + 4})", fmt="0.0%")
    # independence test on the all-days table
    put(ws, "H10", "Prueba de independencia (todos los días)", bold=True)
    put(ws, "H11", "χ² = n·Σ (P_ij − P_i·P_j)² / (P_i·P_j)")
    put(ws, "K11", "=B7*SUMPRODUCT((B11:D13-MMULT(E11:E13,B14:D14))^2/MMULT(E11:E13,B14:D14))", fmt="0.0")
    put(ws, "H12", "gl = (3−1)(3−1)")
    put(ws, "K12", 4)
    put(ws, "H13", "Valor p")
    put(ws, "K13", "=_xlfn.CHISQ.DIST.RT(K11,K12)", fmt="0.00E+00")
    put(ws, "H14", "Si fueran independientes, P(TES baja | dólar sube) sería")
    put(ws, "K14", "=B14", fmt="0.0%")
    put(ws, "H16", "Lectura: cuando el dólar sube, el TES cae casi la mitad de las veces; en pánico, aún más. El dólar sube justo cuando los activos locales sufren: por eso cubre.", wrap=True)
    ws.merge_cells("H16:L16")
    ws.row_dimensions[16].height = 44
    widths(ws, [16, 11, 11, 11, 14, 18, 3, 30, 4, 4, 12, 6])

    ws = wb.create_sheet("Covarianzas")
    title(ws, "Covarianzas y correlaciones (todos los días y por régimen)", "COVARIANZA.M y COEF.DE.CORREL sobre las columnas de Datos; por régimen con SUMAPRODUCTO")
    cols = "BCDEF"
    header(ws, 4, ["Covarianza anual (×252)"] + [NAMES[k] for k in KEYS])
    for i in range(5):
        put(ws, f"A{5 + i}", NAMES[KEYS[i]], bold=True)
        for j in range(5):
            put(ws, f"{cols[j]}{5 + i}", f"=_xlfn.COVARIANCE.S({rng(cols[i])},{rng(cols[j])})*252", fmt="0.0000")
    header(ws, 11, ["Correlación"] + [NAMES[k] for k in KEYS])
    for i in range(5):
        put(ws, f"A{12 + i}", NAMES[KEYS[i]], bold=True)
        for j in range(5):
            put(ws, f"{cols[j]}{12 + i}", f"=CORREL({rng(cols[i])},{rng(cols[j])})", fmt="0.00")
    header(ws, 18, ["Correlación con el dólar", "Calma", "Pánico", "Cambio"])
    for i, k in enumerate(KEYS[1:]):
        r = 19 + i
        c = cols[i + 1]
        put(ws, f"A{r}", NAMES[k], bold=True)
        for col, flag in (("B", f"(1-{rng('H')})"), ("C", rng("H"))):
            nn = f"SUMPRODUCT({flag})"
            sx, sy = f"SUMPRODUCT({flag},{rng('B')})", f"SUMPRODUCT({flag},{rng(c)})"
            cov = f"(SUMPRODUCT({flag},{rng('B')},{rng(c)})-{sx}*{sy}/{nn})"
            vx = f"(SUMPRODUCT({flag},{rng('B')},{rng('B')})-{sx}^2/{nn})"
            vy = f"(SUMPRODUCT({flag},{rng(c)},{rng(c)})-{sy}^2/{nn})"
            put(ws, f"{col}{r}", f"={cov}/SQRT({vx}*{vy})", fmt="0.00")
        put(ws, f"D{r}", f"=C{r}-B{r}", fmt="+0.00;-0.00")
    widths(ws, [26, 14, 14, 14, 14, 14])

    ws = wb.create_sheet("Cobertura")
    title(ws, "¿Qué % en dólares minimiza la volatilidad de la canasta local?", "Canasta local = columna I de Datos (pesos en amarillo en Datos)")
    put(ws, "A4", "σ_L canasta (anual)")
    put(ws, "B4", f"=_xlfn.STDEV.S({rng('I')})*SQRT(252)", fmt="0.00%")
    put(ws, "A5", "σ_U dólar (anual)")
    put(ws, "B5", f"=_xlfn.STDEV.S({rng('B')})*SQRT(252)", fmt="0.00%")
    put(ws, "A6", "Cov canasta-dólar (anual)")
    put(ws, "B6", f"=_xlfn.COVARIANCE.S({rng('I')},{rng('B')})*252", fmt="0.0000")
    put(ws, "A7", "Correlación")
    put(ws, "B7", "=B6/(B4*B5)", fmt="0.000")
    put(ws, "A8", "h* = (σ_L² − cov)/(σ_L² + σ_U² − 2cov)", bold=True)
    put(ws, "B8", "=(B4^2-B6)/(B4^2+B5^2-2*B6)", fmt="0.0%", bold=True, fill=SOFT)
    put(ws, "A9", "Volatilidad con h*")
    put(ws, "B9", "=SQRT((1-B8)^2*B4^2+B8^2*B5^2+2*B8*(1-B8)*B6)", fmt="0.00%")
    put(ws, "A10", "Reducción frente a 100% local")
    put(ws, "B10", "=1-B9/B4", fmt="0.0%")
    header(ws, 12, ["% en dólares (h)", "Volatilidad anual"])
    for i in range(21):
        r = 13 + i
        put(ws, f"A{r}", i * 0.05, BLUE, "0%")
        put(ws, f"B{r}", f"=SQRT((1-A{r})^2*$B$4^2+A{r}^2*$B$5^2+2*A{r}*(1-A{r})*$B$6)", fmt="0.00%")
    ch = LineChart()
    ch.title = "Volatilidad según el % en dólares"
    ch.height, ch.width = 8, 16
    ch.add_data(Reference(ws, min_col=2, min_row=12, max_row=33), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=13, max_row=33))
    ch.y_axis.number_format = "0%"
    ws.add_chart(ch, "D12")
    widths(ws, [44, 16, 3])

    ws = wb.create_sheet("Minima_varianza")
    title(ws, "Portafolio de mínima varianza: TES, Bancolombia, dólares y SPY", "w = Σ⁻¹1 / 1ᵀΣ⁻¹1 con MINVERSA y MMULT (permite pesos negativos)")
    sel = ["tes", "cib", "usd", "spy"]
    idx = [KEYS.index(k) for k in sel]
    header(ws, 4, ["Σ anual"] + [NAMES[k] for k in sel])
    for i, a_ in enumerate(idx):
        put(ws, f"A{5 + i}", NAMES[sel[i]], bold=True)
        for j, b_ in enumerate(idx):
            put(ws, f"{'BCDE'[j]}{5 + i}", f"=Covarianzas!{cols[b_]}{5 + a_}", GREEN, "0.0000")
    header(ws, 10, ["Activo", "(Σ⁻¹1)_i", "Peso sin restricción", "Peso solo largos (Python)"])
    for i in range(4):
        r = 11 + i
        put(ws, f"A{r}", NAMES[sel[i]], bold=True)
        put(ws, f"B{r}", f"=INDEX(MMULT(MINVERSE($B$5:$E$8),{{1;1;1;1}}),{i + 1},1)", fmt="0.00")
        put(ws, f"C{r}", f"=B{r}/SUM($B$11:$B$14)", fmt="0.0%", bold=True)
        put(ws, f"D{r}", m["minvar"]["all"]["long_only_4"][sel[i]], BLUE, "0%")
    put(ws, "A16", "Volatilidad anual (sin restricción) = √(wᵀΣw)")
    put(ws, "C16", "=SQRT(SUMPRODUCT(MMULT(TRANSPOSE(C11:C14),B5:E8),TRANSPOSE(C11:C14)))", fmt="0.00%")
    put(ws, "A17", "Volatilidad anual (solo largos)")
    put(ws, "C17", "=SQRT(SUMPRODUCT(MMULT(TRANSPOSE(D11:D14),B5:E8),TRANSPOSE(D11:D14)))", fmt="0.00%")
    put(ws, "A19", "Para la versión solo largos en Excel: Solver, minimizar C17 cambiando D11:D14 con D ≥ 0 y SUMA = 1. Python la encuentra recorriendo todas las mezclas de 1 en 1 punto.", wrap=True)
    ws.merge_cells("A19:E19")
    ws.row_dimensions[19].height = 30
    widths(ws, [40, 14, 20, 22, 14])
    return wb


def ejercicios(wb):
    ws = wb.create_sheet("Ejercicios")
    title(ws, "Ejercicios tipo parcial (con respuesta)", "Intenta primero sin mirar; los datos en azul vienen del enunciado.")
    ex = [
        ("1. Condicional", "En 1.000 días, el dólar subió en 400; en 250 de esos 400 el COLCAP bajó. ¿P(COLCAP baja | dólar sube)? 4 decimales.",
         [("Días dólar sube", 400), ("Dólar sube y COLCAP baja", 250)], "=ROUND(B{1}/B{0},4)", "Trampa: el denominador es la condición (dólar sube), no el total."),
        ("2. Independencia", "Con los datos del punto 1, P(COLCAP baja) = 45%. ¿Cuánto sería P(dólar sube ∩ COLCAP baja) si fueran independientes? 4 decimales.",
         [("P(dólar sube)", 0.4), ("P(COLCAP baja)", 0.45)], "=ROUND(B{0}*B{1},4)", "Trampa: compara con lo observado (0,25): no son independientes."),
        ("3. Varianza de un portafolio", "60% en TES (σ = 21%) y 40% en dólares (σ = 14%), correlación −0,39. ¿Volatilidad anual del portafolio? 4 decimales.",
         [("a", 0.6), ("σ TES", 0.21), ("b", 0.4), ("σ dólar", 0.14), ("ρ", -0.39)], "=ROUND(SQRT(B{0}^2*B{1}^2+B{2}^2*B{3}^2+2*B{0}*B{2}*B{4}*B{1}*B{3}),4)", "Trampa: el término 2ab·ρ·σσ es negativo y baja el riesgo."),
        ("4. Cobertura óptima", "Canasta local con σ = 18%, dólar con σ = 14%, correlación −0,21. ¿Qué % en dólares minimiza la volatilidad? 4 decimales.",
         [("σ local", 0.18), ("σ dólar", 0.14), ("ρ", -0.21)], "=ROUND((B{0}^2-B{2}*B{0}*B{1})/(B{0}^2+B{1}^2-2*B{2}*B{0}*B{1}),4)", "Trampa: cov = ρ·σ_L·σ_U, no ρ."),
        ("5. Covarianza a correlación", "La covarianza diaria entre el dólar y Bancolombia es 0,000012; las desviaciones diarias son 0,88% y 1,93%. ¿Correlación? 4 decimales.",
         [("cov", 0.000012), ("σ dólar", 0.0088), ("σ Bancolombia", 0.0193)], "=ROUND(B{0}/(B{1}*B{2}),4)", "Trampa: usa desviaciones, no varianzas."),
        ("6. Anualizar", "La varianza diaria del dólar es 0,0000770. ¿Volatilidad anual con 252 días? 4 decimales.",
         [("Varianza diaria", 0.000077), ("Días", 252)], "=ROUND(SQRT(B{0}*B{1}),4)", "Trampa: varianza × 252, luego raíz; no √252 sobre la varianza."),
    ]
    header(ws, 4, ["Ejercicio", "Dato", "Valor"])
    r = 5
    for name, text, data, formula, trap in ex:
        put(ws, f"A{r}", name, bold=True, fill=SOFT)
        ws.merge_cells(f"A{r}:F{r}")
        r += 1
        put(ws, f"A{r}", text, wrap=True)
        ws.merge_cells(f"A{r}:F{r}")
        ws.row_dimensions[r].height = 46
        r += 1
        cells = []
        for lab, v in data:
            put(ws, f"A{r}", lab)
            put(ws, f"B{r}", v, BLUE, "0.00%" if isinstance(v, float) and abs(v) < 1 and v >= 0.001 else ("0.0000000" if isinstance(v, float) and abs(v) < 0.001 else "#,##0.##"))
            cells.append(r)
            r += 1
        put(ws, f"A{r}", "Respuesta", bold=True)
        put(ws, f"B{r}", formula.format(*cells), fmt="0.####", bold=True, fill=YELLOW)
        r += 1
        put(ws, f"A{r}", trap, wrap=True)
        font(ws[f"A{r}"], color="B3412E", italic=True)
        ws.merge_cells(f"A{r}:F{r}")
        ws.row_dimensions[r].height = 30
        r += 2
    widths(ws, [48, 16, 14, 14, 14, 14])


def main():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    a = json.loads((ROOT / "outputs" / "app_data.json").read_text())
    XL.mkdir(exist_ok=True)
    teoria(m).save(XL / "83_Teoria_Dependencia_Conjunta.xlsx")
    wb = esqueleto(m, a)
    ejercicios(wb)
    for s in wb.worksheets:
        s.sheet_view.showGridLines = False
    wb.save(XL / "83_Esqueleto_Cobertura_Cambiaria.xlsx")


if __name__ == "__main__":
    main()

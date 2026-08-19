"""
Plan Indicativo 2024-2027 · Guaviare
Dashboard interactivo (Streamlit) para la evaluación 2024-2025 del Plan
Indicativo del Plan de Desarrollo Territorial. Gobernación del Guaviare.
"""

import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# Configuración de página y estilo institucional
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Plan Indicativo 2024-2027 · Guaviare",
    page_icon="assets/logo_gobernacion.png" if Path("assets/logo_gobernacion.png").exists() else "📊",
    layout="wide",
)

BLUE = "#0765AD"
BLUE_DARK = "#054C85"
GREEN = "#00A859"
GOLD = "#E8A317"
GOLD_TEXT = "#92610A"
RED = "#ED3237"
TEAL = "#0E8C7F"
SKY = "#4FA8D8"
INK = "#1B2733"
INK_DIM = "#5B6B7C"
BG = "#F5F7FA"
PANEL = "#FFFFFF"
LINE = "#E1E7EE"
PALETTE = [BLUE, GREEN, GOLD, RED, SKY, TEAL, "#8A98A8"]

st.markdown(
    f"""
    <style>
      .stApp {{ background-color: {BG}; color: {INK}; }}
      section[data-testid="stSidebar"] {{ background-color: {PANEL}; border-right: 1px solid {LINE}; }}
      h1, h2, h3 {{ color: {INK} !important; font-family: 'Montserrat', sans-serif; }}
      div[data-testid="stMetric"] {{
          background-color: {PANEL}; border: 1px solid {LINE}; border-top: 3px solid {BLUE};
          padding: 14px 16px; border-radius: 8px; box-shadow: 0 1px 2px rgba(16,40,64,0.06);
      }}
      div[data-testid="stMetricValue"] {{ color: {BLUE_DARK}; font-weight: 700; }}
      div[data-testid="stMetricLabel"] {{ color: {INK_DIM}; }}
      .block-container {{ padding-top: 1.5rem; }}
      hr {{ border-color: {LINE}; }}
      .flagbar {{ height: 6px; width: 100%; margin: -1.5rem 0 1.2rem 0;
          background: linear-gradient(90deg, {BLUE} 0 25%, {GREEN} 25% 50%, {GOLD} 50% 75%, {RED} 75% 100%); }}
      .pps-box {{ background: #EAF3FB; border-left: 4px solid {BLUE}; border-radius: 4px;
          padding: 14px 18px; margin-bottom: 18px; font-size: 14px; line-height: 1.6; color: {INK}; }}
      .pps-box strong {{ color: {BLUE_DARK}; }}
      .pill-low {{ background: #FDECEC; color: #A8171A; padding: 2px 9px; border-radius: 12px; font-size: 12px; font-weight: 700; }}
      .pill-mid {{ background: #FFF6E2; color: {GOLD_TEXT}; padding: 2px 9px; border-radius: 12px; font-size: 12px; font-weight: 700; }}
      .pill-high {{ background: #E8F7EF; color: #076B3C; padding: 2px 9px; border-radius: 12px; font-size: 12px; font-weight: 700; }}
      div[data-testid="stPlotlyChart"] {{
          background-color: #FFFFFF; border: 1px solid {LINE}; border-radius: 8px;
          padding: 14px 16px; box-shadow: 0 1px 2px rgba(16,40,64,0.05);
      }}
      div[data-testid="stDataFrame"] {{
          background-color: #FFFFFF; border: 1px solid {LINE}; border-radius: 8px;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="flagbar"></div>', unsafe_allow_html=True)


def _img_b64(path: str):
    p = Path(path)
    if not p.exists():
        return None
    import base64
    return base64.b64encode(p.read_bytes()).decode("ascii")


_gob_logo = _img_b64("assets/logo_gobernacion.png")
_plan_logo = _img_b64("assets/logo_planeacion.png")

if _gob_logo:
    st.markdown(
        f"""
        <div style="position:relative; text-align:center; margin: 4px 0 6px;">
          <img src="data:image/png;base64,{_gob_logo}" style="height:150px; width:auto;">
          {f'<img src="data:image/png;base64,{_plan_logo}" style="position:absolute; top:14px; right:0; height:42px; width:auto;">' if _plan_logo else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.caption("Gobernación del Guaviare")


st.markdown(
    '<div class="pps-box">El <strong>Plan Indicativo</strong> es el instrumento de programación '
    "cuatrienal que traduce el Plan de Desarrollo Territorial en metas físicas y financieras "
    "anualizadas para cada Secretaría. Este panel presenta la <strong>evaluación del bienio "
    "2024&ndash;2025</strong>, comparando lo programado frente a lo alcanzado en cada indicador "
    "de producto, y la programación presupuestal hasta 2027.</div>",
    unsafe_allow_html=True,
)

DATA_PATH = "data/plan_indicativo_2024_2027.xlsx"

LINEA = "Linea Estrategica / Dimension /Eje / Pilar "
SECTOR = "Nombre del sector de inversión con el que se financiará la intervención"
DEP = "Dependencia responsable"
PROGRAMA = "Nombre del Programa aprobado en el PDT"
PRODUCTO = "Nombre del Producto aprobado en el PDT"
ODS_COL = "ODS"

BUDGET_YEARS = {
    2024: {
        "propios": "Recursos propios 2024",
        "sgp": ["SGP Educación 2024 (valores en pesos)", " SGP Salud 2024 (valores en pesos)", "SGP APSB 2024",
                "SGP Cultura 2024", "SGP Deporte 2024", "SGP Libre Inversión 2024",
                "SGP Libre Destinación 42% Mpios 4, 5 y 6 Cat 2024", "SGP Alimentación Escolar 2024",
                "SGP Primera Infancia 2024"],
        "regalias": " Regalías 2024",
        "cofin": ["Cofinanciación Departamento 2024", "Cofinanciación Nación 2024"],
        "credito": "Crédito 2024",
        "otros": "Otros 2024",
        "total": "Total  2024",
    },
    2025: {
        "propios": "Recursos propios 2025",
        "sgp": ["SGP Educación 2025 (valores en pesos)", " SGP Salud 2025 (valores en pesos)", "SGP APSB 2025",
                "SGP Cultura 2025", "SGP Deporte 2025", "SGP Libre Inversión 2025",
                "SGP Libre Destinación 42% Mpios 4, 5 y 6 Cat 2025", "SGP Alimentación Escolar 2025",
                "SGP Primera Infancia 2025"],
        "regalias": " Regalías 2025",
        "cofin": ["Cofinanciación Departamento 2025", "Cofinanciación Nación 2025"],
        "credito": "Crédito 2025",
        "otros": "Otros 2025",
        "total": "Total  2025",
    },
    2026: {
        "propios": "Recursos propios 2026",
        "sgp": ["SGP Educación 2026 (valores en pesos)", " SGP Salud 2026 (valores en pesos)", "SGP APSB 2026",
                "SGP Cultura 2026", "SGP Deporte 2026", "SGP Libre Inversión 2026",
                "SGP Libre Destinación 42% Mpios 4, 5 y 6 Cat 2026", "SGP Alimentación Escolar 2026",
                "SGP Primera Infancia 2026"],
        "regalias": " Regalías 2026",
        "cofin": ["Cofinanciación Departamento 2026", "Cofinanciación Nación 2026"],
        "credito": "Crédito 2026",
        "otros": "Otros 2026",
        "total": "Total  2026",
    },
    2027: {
        "propios": "Recursos propios 2027",
        "sgp": ["SGP Educación 2027 (valores en pesos)", " SGP Salud 2027 (valores en pesos)", "SGP APSB 2027",
                "SGP Cultura 2027", "SGP Deporte 2027", "SGP Libre Inversión 2027",
                "SGP Libre Destinación 42% Mpios 4, 5 y 6 Cat 2027", "SGP Alimentación Escolar 2027",
                "SGP Primera Infancia 2027"],
        "regalias": " Regalías 2027",
        "cofin": ["Cofinanciación Departamento 2027", "Cofinanciación Nación 2027"],
        "credito": "Crédito 2027",
        "otros": "Otros 2027",
        "total": "Total  2027",
    },
}


def to_num(x):
    if pd.isna(x):
        return np.nan
    try:
        return float(x)
    except (TypeError, ValueError):
        try:
            return float(str(x).replace(",", "."))
        except (TypeError, ValueError):
            return np.nan


def norm_dep(x):
    if pd.isna(x):
        return x
    xu = x.upper()
    if xu.startswith("DAPG") and "/" not in x and "-" not in x:
        return "DAPG"
    return x


def parse_ods(x):
    if pd.isna(x):
        return []
    return [int(p) for p in re.split(r"[-,/]", str(x)) if p.strip().isdigit()]


@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name="Hoja1", header=3)

    for col in (LINEA, SECTOR, DEP):
        df[col] = df[col].astype(str).str.strip()
        df.loc[df[col].isin(["nan", "None"]), col] = np.nan

    df["_dep_norm"] = df[DEP].apply(norm_dep)

    df["_cump24"] = df["% cumplimiento "].astype(float)
    df["_cump25"] = df["% cumplimiento .1"].astype(float)
    df["_cump_actual"] = df["_cump25"].where(df["_cump25"].notna(), df["_cump24"])
    df["_cump24_capped"] = df["_cump24"].clip(upper=1.0)
    df["_cump25_capped"] = df["_cump25"].clip(upper=1.0)
    df["_cump_actual_capped"] = df["_cump_actual"].clip(upper=1.0)

    for y, cols in BUDGET_YEARS.items():
        df[f"propios_{y}"] = df[cols["propios"]].apply(to_num)
        df[f"sgp_{y}"] = sum(df[c].apply(to_num) for c in cols["sgp"])
        df[f"regalias_{y}"] = df[cols["regalias"]].apply(to_num)
        df[f"cofin_{y}"] = sum(df[c].apply(to_num) for c in cols["cofin"])
        df[f"credito_{y}"] = df[cols["credito"]].apply(to_num)
        df[f"otros_{y}"] = df[cols["otros"]].apply(to_num)
        df[f"total_{y}"] = df[cols["total"]].apply(to_num)

    df["_total_periodo"] = df[[f"total_{y}" for y in BUDGET_YEARS]].sum(axis=1, skipna=True)
    df["_ods_list"] = df[ODS_COL].apply(parse_ods)
    return df


if not Path(DATA_PATH).exists():
    st.error(f"No se encontró el archivo de datos en `{DATA_PATH}`. Sube el Excel a esa ruta del repositorio.")
    st.stop()

df = load_data(DATA_PATH)

# ---------------------------------------------------------------------------
# Helpers de estilo Plotly (mismo lenguaje visual del resto de paneles)
# ---------------------------------------------------------------------------
def style_fig(fig):
    fig.update_layout(
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color=INK, family="Inter, sans-serif", size=13),
        margin=dict(l=10, r=10, t=10, b=10),
        legend=dict(font=dict(color=INK, size=12)),
    )
    fig.update_xaxes(
        gridcolor=LINE, zerolinecolor=LINE,
        tickfont=dict(color=INK, size=12),
        title_font=dict(color=INK, size=12),
    )
    fig.update_yaxes(
        gridcolor=LINE, zerolinecolor=LINE,
        tickfont=dict(color=INK, size=12),
        title_font=dict(color=INK, size=12),
    )
    return fig


def bar_chart(pairs, color, height=320, pct=True):
    """pairs: list of (label, value) already sorted desc."""
    labels = [p[0] for p in pairs]
    values = [p[1] for p in pairs]
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=color))
    fig.update_yaxes(autorange="reversed")
    if pct:
        fig.update_xaxes(range=[0, max(100, max(values) if values else 100)])
    fig.update_layout(height=height)
    return style_fig(fig)


def donut_chart(labels, values, colors, height=300):
    fig = go.Figure(go.Pie(labels=labels, values=values, hole=0.62,
                            marker=dict(colors=colors, line=dict(color=PANEL, width=3))))
    fig.update_layout(height=height)
    return style_fig(fig)


def pill(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    cls = "pill-low" if v < 50 else ("pill-mid" if v < 100 else "pill-high")
    return f'<span class="{cls}">{v:.1f}%</span>'


def fmt_millones(v):
    if v >= 1_000_000:
        return f"${v/1_000_000:,.1f} B"
    if v >= 1_000:
        return f"${v/1_000:,.1f} MM"
    return f"${v:,.0f} M"


# ---------------------------------------------------------------------------
# Filtro
# ---------------------------------------------------------------------------
lineas = sorted(df[LINEA].dropna().unique())
sel_linea = st.selectbox("Línea estratégica", ["Todas las líneas estratégicas"] + lineas)
sub = df if sel_linea == "Todas las líneas estratégicas" else df[df[LINEA] == sel_linea]

st.title(f"{len(sub):,} indicadores de producto en seguimiento".replace(",", "."))
st.caption(
    "Explora el avance físico y la programación financiera del Plan Indicativo por línea "
    "estratégica, sector de inversión y dependencia responsable."
)

# ---------------------------------------------------------------------------
# 00. Panorama general
# ---------------------------------------------------------------------------
st.subheader("00 · Panorama general")


def mean_capped(col):
    s = sub[col].dropna()
    return round(float(s.mean()) * 100, 1) if len(s) else None


sem = sub["_cump_actual_capped"].dropna()
cumplida = int((sem >= 1.0).sum())
progreso = int(((sem >= 0.5) & (sem < 1.0)).sum())
rezagada = int((sem < 0.5).sum())
sin_dato = len(sub) - len(sem)

total_periodo = sub[[f"total_{y}" for y in BUDGET_YEARS]].sum().sum()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Indicadores de producto", f"{len(sub):,}".replace(",", "."))
k2.metric("Cumplimiento promedio 2024", f"{mean_capped('_cump24_capped')}%" if mean_capped("_cump24_capped") is not None else "—")
k3.metric("Cumplimiento promedio 2025", f"{mean_capped('_cump25_capped')}%" if mean_capped("_cump25_capped") is not None else "—")
k4.metric("Presupuesto programado 2024-2027", fmt_millones(total_periodo))
k5.metric("Metas rezagadas (<50%)", f"{rezagada:,}".replace(",", "."))

st.caption(
    f"🟢 {cumplida} cumplidas (≥100%) · 🟡 {progreso} en progreso (50–99%) · "
    f"🔴 {rezagada} rezagadas (<50%) · ⚪ {sin_dato} sin dato reportado"
)

# ---------------------------------------------------------------------------
# 01. Estado de avance
# ---------------------------------------------------------------------------
st.subheader("01 · Estado de avance de las metas")
st.caption(
    "Clasificación según el % de avance más reciente (2025, o 2024 si aún no hay dato de 2025). "
    "Se limita la sobre-ejecución a 100% para que no distorsione el promedio."
)
c1, c2 = st.columns(2)
with c1:
    st.markdown("**Semáforo de cumplimiento**")
    st.plotly_chart(
        donut_chart(
            ["Cumplida (≥100%)", "En progreso (50–99%)", "Rezagada (<50%)", "Sin dato"],
            [cumplida, progreso, rezagada, sin_dato],
            [GREEN, GOLD, RED, "#C7D0DA"],
        ),
        use_container_width=True,
    )
with c2:
    st.markdown("**Cumplimiento por sector de inversión**")
    sector_rows = []
    for sec, g in sub.groupby(SECTOR):
        vals = g["_cump_actual_capped"].dropna()
        if len(vals) == 0:
            continue
        sector_rows.append((sec, round(float(vals.mean()) * 100, 1)))
    sector_rows.sort(key=lambda r: -r[1])
    st.plotly_chart(bar_chart(sector_rows[:12], BLUE, height=300), use_container_width=True)

# ---------------------------------------------------------------------------
# 02. Dependencias
# ---------------------------------------------------------------------------
st.subheader("02 · Cumplimiento por dependencia responsable")
dep_rows = []
for dep, g in sub.groupby("_dep_norm"):
    vals = g["_cump_actual_capped"].dropna()
    if len(vals) == 0:
        continue
    dep_rows.append((dep, round(float(vals.mean()) * 100, 1)))
dep_rows.sort(key=lambda r: -r[1])
st.plotly_chart(bar_chart(dep_rows[:14], TEAL, height=420), use_container_width=True)

# ---------------------------------------------------------------------------
# 03. Programación financiera
# ---------------------------------------------------------------------------
st.subheader("03 · Programación financiera 2024-2027")
st.caption(
    "Fuentes de financiación programadas por año, en millones de pesos colombianos (COP). SGP agrupa "
    "educación, salud, APSB, cultura, deporte, libre inversión, libre destinación, alimentación escolar "
    "y primera infancia."
)
cats = [("propios", "Recursos propios", BLUE), ("sgp", "SGP", TEAL), ("regalias", "Regalías", GOLD),
        ("cofin", "Cofinanciación", SKY), ("credito", "Crédito", RED), ("otros", "Otros", "#8A6FB5")]
years = list(BUDGET_YEARS.keys())
budget_long = []
for y in years:
    for key, label, color in cats:
        budget_long.append({"Año": str(y), "Fuente": label, "Millones COP": round(float(sub[f"{key}_{y}"].sum()) / 1e6, 1)})
budget_df = pd.DataFrame(budget_long)
fig_pres = px.bar(budget_df, x="Año", y="Millones COP", color="Fuente", barmode="stack",
                   color_discrete_sequence=[c for _, _, c in cats])
fig_pres.update_layout(height=380)
st.plotly_chart(style_fig(fig_pres), use_container_width=True)

# ---------------------------------------------------------------------------
# 04. ODS
# ---------------------------------------------------------------------------
st.subheader("04 · Articulación con los Objetivos de Desarrollo Sostenible")
ODS_LABELS = {
    1: "1 Fin de la pobreza", 2: "2 Hambre cero", 3: "3 Salud y bienestar", 4: "4 Educación de calidad",
    5: "5 Igualdad de género", 6: "6 Agua limpia y saneamiento", 7: "7 Energía asequible",
    8: "8 Trabajo decente", 9: "9 Industria e infraestructura", 10: "10 Reducción de desigualdades",
    11: "11 Ciudades sostenibles", 12: "12 Producción y consumo responsables", 13: "13 Acción por el clima",
    14: "14 Vida submarina", 15: "15 Vida de ecosistemas terrestres", 16: "16 Paz, justicia e instituciones",
    17: "17 Alianzas para los objetivos",
}
ods_counter = {}
for lst in sub["_ods_list"]:
    for o in lst:
        ods_counter[o] = ods_counter.get(o, 0) + 1
ods_rows = sorted([(ODS_LABELS.get(k, f"ODS {k}"), v) for k, v in ods_counter.items()], key=lambda r: int(r[0].split()[0]))
st.plotly_chart(bar_chart(ods_rows, GREEN, height=340, pct=False), use_container_width=True)

# ---------------------------------------------------------------------------
# 05. Comparativo 2024 vs 2025
# ---------------------------------------------------------------------------
st.subheader("05 · Comparativo de avance físico 2024 vs. 2025")
both = sub.dropna(subset=["_cump24", "_cump25"])
mejoro = int((both["_cump25"] > both["_cump24"]).sum())
empeoro = int((both["_cump25"] < both["_cump24"]).sum())
igual = int((both["_cump25"] == both["_cump24"]).sum())
m1, m2, m3 = st.columns(3)
m1.metric("Metas que mejoraron", f"{mejoro:,}".replace(",", "."))
m2.metric("Sin cambio", f"{igual:,}".replace(",", "."))
m3.metric("Metas que retrocedieron", f"{empeoro:,}".replace(",", "."))

comp_rows = []
for sec, g in sub.groupby(SECTOR):
    v24 = g["_cump24_capped"].dropna()
    v25 = g["_cump25_capped"].dropna()
    if len(v24) == 0 and len(v25) == 0:
        continue
    comp_rows.append({
        "Sector": sec,
        "2024": round(float(v24.mean()) * 100, 1) if len(v24) else None,
        "2025": round(float(v25.mean()) * 100, 1) if len(v25) else None,
        "n": len(g),
    })
comp_rows.sort(key=lambda r: -r["n"])
comp_df = pd.DataFrame(comp_rows[:12]).melt(id_vars=["Sector", "n"], value_vars=["2024", "2025"],
                                              var_name="Año", value_name="Cumplimiento")
fig_comp = px.bar(comp_df, x="Cumplimiento", y="Sector", color="Año", orientation="h", barmode="group",
                   color_discrete_map={"2024": SKY, "2025": BLUE})
fig_comp.update_layout(height=380)
fig_comp.update_yaxes(autorange="reversed")
st.plotly_chart(style_fig(fig_comp), use_container_width=True)

# ---------------------------------------------------------------------------
# 06. Cumplimiento por línea estratégica (siempre completo)
# ---------------------------------------------------------------------------
st.subheader("06 · Cumplimiento por línea estratégica")
st.caption("Comparación fija entre las cuatro líneas del Plan de Desarrollo Territorial (no depende del filtro).")
resumen_lineas = []
for l, g in df.groupby(LINEA):
    v24 = g["_cump24_capped"].dropna()
    v25 = g["_cump25_capped"].dropna()
    resumen_lineas.append({
        "Línea": l,
        "2024": round(float(v24.mean()) * 100, 1) if len(v24) else None,
        "2025": round(float(v25.mean()) * 100, 1) if len(v25) else None,
        "n": len(g),
    })
rl_df = pd.DataFrame(resumen_lineas).melt(id_vars=["Línea", "n"], value_vars=["2024", "2025"],
                                            var_name="Año", value_name="Cumplimiento")
fig_rl = px.bar(rl_df, x="Cumplimiento", y="Línea", color="Año", orientation="h", barmode="group",
                 color_discrete_map={"2024": SKY, "2025": BLUE})
fig_rl.update_layout(height=300)
fig_rl.update_yaxes(autorange="reversed")
st.plotly_chart(style_fig(fig_rl), use_container_width=True)

# ---------------------------------------------------------------------------
# 07. Presupuesto vs avance físico
# ---------------------------------------------------------------------------
st.subheader("07 · Presupuesto vs. avance físico")
st.caption(
    "Cada punto es una meta de producto. Eje X: presupuesto total 2024-2027 (escala logarítmica). "
    "Eje Y: % de avance más reciente (tope 300%)."
)
disp = sub.dropna(subset=["_cump_actual"]).copy()
disp = disp[disp["_total_periodo"] > 0]
disp["_avance_pct"] = (disp["_cump_actual"].clip(upper=3.0) * 100).round(1)
disp["_presupuesto_m"] = (disp["_total_periodo"] / 1e6).round(1)
disp["_color"] = np.where(disp["_avance_pct"] >= 100, "Cumplida", np.where(disp["_avance_pct"] >= 50, "En progreso", "Rezagada"))
fig_disp = px.scatter(
    disp, x="_presupuesto_m", y="_avance_pct", color="_color", log_x=True,
    hover_data={PRODUCTO: True, "_dep_norm": True, "_presupuesto_m": ':.1f', "_avance_pct": ':.1f'},
    color_discrete_map={"Cumplida": GREEN, "En progreso": GOLD, "Rezagada": RED},
    labels={"_presupuesto_m": "Presupuesto 2024-2027 (millones COP, escala log)", "_avance_pct": "% de avance", "_color": "Estado"},
)
fig_disp.update_layout(height=420)
st.plotly_chart(style_fig(fig_disp), use_container_width=True)

# ---------------------------------------------------------------------------
# 08. Presupuesto por dependencia
# ---------------------------------------------------------------------------
st.subheader("08 · Presupuesto programado por dependencia")
dep_budget_rows = []
for dep, g in sub.groupby("_dep_norm"):
    tot = float(g["_total_periodo"].sum())
    if tot <= 0:
        continue
    dep_budget_rows.append((dep, round(tot / 1e6, 1)))
dep_budget_rows.sort(key=lambda r: -r[1])
st.plotly_chart(bar_chart(dep_budget_rows[:14], TEAL, height=420, pct=False), use_container_width=True)

# ---------------------------------------------------------------------------
# 09. Buscador
# ---------------------------------------------------------------------------
st.subheader("09 · Buscador de indicadores")
st.caption("Busca por nombre de producto, programa, dependencia o sector, dentro de la línea estratégica seleccionada.")
query = st.text_input("Buscar", placeholder="p. ej. vía terciaria, Secretaría de Salud, vacunación...")
tabla = sub[[PRODUCTO, PROGRAMA, SECTOR, "_dep_norm", "_cump24", "_cump25", "_total_periodo"]].copy()
tabla.columns = ["Producto", "Programa", "Sector", "Dependencia", "2024 (%)", "2025 (%)", "Presupuesto (M COP)"]
tabla["2024 (%)"] = (tabla["2024 (%)"] * 100).round(1)
tabla["2025 (%)"] = (tabla["2025 (%)"] * 100).round(1)
tabla["Presupuesto (M COP)"] = (tabla["Presupuesto (M COP)"] / 1e6).round(1)
if query:
    q = query.lower()
    mask = tabla[["Producto", "Programa", "Sector", "Dependencia"]].apply(
        lambda col: col.astype(str).str.lower().str.contains(q, na=False)
    ).any(axis=1)
    tabla = tabla[mask]
st.caption(f"{len(tabla):,} resultado(s)".replace(",", "."))
st.dataframe(tabla.reset_index(drop=True), use_container_width=True, height=380)

# ---------------------------------------------------------------------------
# 10. Rezagadas y destacadas
# ---------------------------------------------------------------------------
st.subheader("10 · Metas que requieren atención y metas destacadas")
r1, r2 = st.columns(2)
with r1:
    st.markdown("**Metas rezagadas**")
    worst = sub.dropna(subset=["_cump_actual"]).sort_values("_cump_actual").head(12)
    for _, r in worst.iterrows():
        st.markdown(
            f"{pill(round(float(r['_cump_actual'])*100,1))} &nbsp; **{str(r[PRODUCTO])[:90]}**"
            f"<br><span style='color:{INK_DIM}; font-size:12px;'>{r['_dep_norm'] or '—'}</span>",
            unsafe_allow_html=True,
        )
        st.markdown("<hr style='margin:6px 0;'>", unsafe_allow_html=True)
with r2:
    st.markdown("**Metas destacadas**")
    best = sub.dropna(subset=["_cump_actual"])
    best = best[best["_cump_actual"] <= 10].sort_values("_cump_actual", ascending=False).head(8)
    for _, r in best.iterrows():
        st.markdown(
            f"{pill(round(float(r['_cump_actual'])*100,1))} &nbsp; **{str(r[PRODUCTO])[:90]}**"
            f"<br><span style='color:{INK_DIM}; font-size:12px;'>{r['_dep_norm'] or '—'}</span>",
            unsafe_allow_html=True,
        )
        st.markdown("<hr style='margin:6px 0;'>", unsafe_allow_html=True)

st.markdown("---")
st.caption(
    "⚑ Nota de calidad de datos — los promedios de cumplimiento excluyen indicadores sin dato "
    "reportado en el año correspondiente y limitan la sobre-ejecución a 100% para evitar que "
    "valores atípicos distorsionen el promedio. Las cifras de presupuesto están en millones de "
    "pesos colombianos (COP) y corresponden a la programación indicativa, no a la ejecución "
    f"presupuestal certificada. Fuente: Plan Indicativo 2024-2027, evaluación 2024-2025 · {len(df):,} "
    "indicadores de producto totales · Gobernación del Guaviare, Colombia.".replace(",", ".")
)

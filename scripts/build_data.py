import pandas as pd
import numpy as np
import json, re

SRC = "/mnt/user-data/uploads/1__Plan_Indicativo_2024-2027_Evalaución__-2024-2025__Definitivo__1_.xlsx"
df = pd.read_excel(SRC, sheet_name="Hoja1", header=3)

LINEA = 'Linea Estrategica / Dimension /Eje / Pilar '
SECTOR = 'Nombre del sector de inversión con el que se financiará la intervención'
DEP = 'Dependencia responsable'
PROGRAMA = 'Nombre del Programa aprobado en el PDT'
PRODUCTO = 'Nombre del Producto aprobado en el PDT'
ODS_COL = 'ODS'

df[LINEA] = df[LINEA].astype(str).str.strip(); df.loc[df[LINEA].isin(['nan','None']), LINEA] = np.nan
df[SECTOR] = df[SECTOR].astype(str).str.strip(); df.loc[df[SECTOR].isin(['nan','None']), SECTOR] = np.nan
df[DEP] = df[DEP].astype(str).str.strip(); df.loc[df[DEP].isin(['nan','None']), DEP] = np.nan

def norm_dep(x):
    if pd.isna(x): return x
    xu = x.upper()
    if xu.startswith('DAPG') and '/' not in x and '-' not in x:
        return 'DAPG'
    return x
df['_dep_norm'] = df[DEP].apply(norm_dep)

def to_num(x):
    if pd.isna(x): return np.nan
    try: return float(x)
    except:
        try: return float(str(x).replace(',', '.'))
        except: return np.nan

c24 = df['% cumplimiento '].astype(float)
c25 = df['% cumplimiento .1'].astype(float)
df['_cump24'] = c24
df['_cump25'] = c25
df['_cump_actual'] = df['_cump25'].where(df['_cump25'].notna(), df['_cump24'])
df['_cump24_capped'] = df['_cump24'].clip(upper=1.0)
df['_cump25_capped'] = df['_cump25'].clip(upper=1.0)
df['_cump_actual_capped'] = df['_cump_actual'].clip(upper=1.0)

BUDGET_YEARS = {
    2024: {'propios':'Recursos propios 2024','sgp':['SGP Educación 2024 (valores en pesos)',' SGP Salud 2024 (valores en pesos)','SGP APSB 2024','SGP Cultura 2024','SGP Deporte 2024','SGP Libre Inversión 2024','SGP Libre Destinación 42% Mpios 4, 5 y 6 Cat 2024','SGP Alimentación Escolar 2024','SGP Primera Infancia 2024'],'regalias':' Regalías 2024','cofin':['Cofinanciación Departamento 2024','Cofinanciación Nación 2024'],'credito':'Crédito 2024','otros':'Otros 2024','total':'Total  2024'},
    2025: {'propios':'Recursos propios 2025','sgp':['SGP Educación 2025 (valores en pesos)',' SGP Salud 2025 (valores en pesos)','SGP APSB 2025','SGP Cultura 2025','SGP Deporte 2025','SGP Libre Inversión 2025','SGP Libre Destinación 42% Mpios 4, 5 y 6 Cat 2025','SGP Alimentación Escolar 2025','SGP Primera Infancia 2025'],'regalias':' Regalías 2025','cofin':['Cofinanciación Departamento 2025','Cofinanciación Nación 2025'],'credito':'Crédito 2025','otros':'Otros 2025','total':'Total  2025'},
    2026: {'propios':'Recursos propios 2026','sgp':['SGP Educación 2026 (valores en pesos)',' SGP Salud 2026 (valores en pesos)','SGP APSB 2026','SGP Cultura 2026','SGP Deporte 2026','SGP Libre Inversión 2026','SGP Libre Destinación 42% Mpios 4, 5 y 6 Cat 2026','SGP Alimentación Escolar 2026','SGP Primera Infancia 2026'],'regalias':' Regalías 2026','cofin':['Cofinanciación Departamento 2026','Cofinanciación Nación 2026'],'credito':'Crédito 2026','otros':'Otros 2026','total':'Total  2026'},
    2027: {'propios':'Recursos propios 2027','sgp':['SGP Educación 2027 (valores en pesos)',' SGP Salud 2027 (valores en pesos)','SGP APSB 2027','SGP Cultura 2027','SGP Deporte 2027','SGP Libre Inversión 2027','SGP Libre Destinación 42% Mpios 4, 5 y 6 Cat 2027','SGP Alimentación Escolar 2027','SGP Primera Infancia 2027'],'regalias':' Regalías 2027','cofin':['Cofinanciación Departamento 2027','Cofinanciación Nación 2027'],'credito':'Crédito 2027','otros':'Otros 2027','total':'Total  2027'},
}
numcols = {}
for y, cols in BUDGET_YEARS.items():
    numcols[f'propios_{y}'] = df[cols['propios']].apply(to_num)
    numcols[f'sgp_{y}'] = sum(df[c].apply(to_num) for c in cols['sgp'])
    numcols[f'regalias_{y}'] = df[cols['regalias']].apply(to_num)
    numcols[f'cofin_{y}'] = sum(df[c].apply(to_num) for c in cols['cofin'])
    numcols[f'credito_{y}'] = df[cols['credito']].apply(to_num)
    numcols[f'otros_{y}'] = df[cols['otros']].apply(to_num)
    numcols[f'total_{y}'] = df[cols['total']].apply(to_num)
numdf = pd.DataFrame(numcols)
df = pd.concat([df, numdf], axis=1)
df['_total_periodo'] = df[[f'total_{y}' for y in BUDGET_YEARS]].sum(axis=1, skipna=True)

def parse_ods(x):
    if pd.isna(x): return []
    return [int(p) for p in re.split(r'[-,/]', str(x)) if p.strip().isdigit()]
df['_ods_list'] = df[ODS_COL].apply(parse_ods)

def subset_agg(sub: pd.DataFrame):
    n = len(sub)
    def mean_capped(col):
        s = sub[col].dropna()
        return round(float(s.mean())*100, 1) if len(s) else None

    sem = sub['_cump_actual_capped'].dropna()
    n_sem = len(sem)
    cumplida = int((sem >= 1.0).sum()); progreso = int(((sem >= 0.5) & (sem < 1.0)).sum())
    rezagada = int((sem < 0.5).sum()); sin_dato = n - n_sem

    sector_rows = []
    for sec, g in sub.groupby(SECTOR):
        vals = g['_cump_actual_capped'].dropna()
        if len(vals)==0: continue
        sector_rows.append((sec, round(float(vals.mean())*100,1), len(g)))
    sector_rows.sort(key=lambda r:-r[2])

    dep_rows = []
    for dep, g in sub.groupby('_dep_norm'):
        vals = g['_cump_actual_capped'].dropna()
        if len(vals)==0: continue
        dep_rows.append((dep, round(float(vals.mean())*100,1), len(g)))
    dep_rows.sort(key=lambda r:-r[2])

    budget = {}
    for y in BUDGET_YEARS:
        budget[str(y)] = {k: round(float(sub[f'{k}_{y}'].sum())/1e6,1) for k in ['propios','sgp','regalias','cofin','credito','otros','total']}

    ods_counter = {}
    for lst in sub['_ods_list']:
        for o in lst: ods_counter[o] = ods_counter.get(o,0)+1

    worst = sub.dropna(subset=['_cump_actual']).sort_values('_cump_actual')
    top_rezago = [{
        'programa': None if pd.isna(r[PROGRAMA]) else str(r[PROGRAMA])[:90],
        'producto': None if pd.isna(r[PRODUCTO]) else str(r[PRODUCTO])[:110],
        'dependencia': None if pd.isna(r['_dep_norm']) else str(r['_dep_norm']),
        'cumplimiento': round(float(r['_cump_actual'])*100,1),
    } for _, r in worst.head(12).iterrows()]

    best = sub.dropna(subset=['_cump_actual'])
    best = best[best['_cump_actual']<=10].sort_values('_cump_actual', ascending=False)
    top_best = [{
        'programa': None if pd.isna(r[PROGRAMA]) else str(r[PROGRAMA])[:90],
        'producto': None if pd.isna(r[PRODUCTO]) else str(r[PRODUCTO])[:110],
        'dependencia': None if pd.isna(r['_dep_norm']) else str(r['_dep_norm']),
        'cumplimiento': round(float(r['_cump_actual'])*100,1),
    } for _, r in best.head(8).iterrows()]

    comp_rows = []
    for sec, g in sub.groupby(SECTOR):
        v24 = g['_cump24_capped'].dropna(); v25 = g['_cump25_capped'].dropna()
        if len(v24)==0 and len(v25)==0: continue
        comp_rows.append({'nombre': sec,
            'cump24': round(float(v24.mean())*100,1) if len(v24) else None,
            'cump25': round(float(v25.mean())*100,1) if len(v25) else None,
            'n': len(g)})
    comp_rows.sort(key=lambda r: -r['n'])

    both = sub.dropna(subset=['_cump24','_cump25'])
    mejoro = int((both['_cump25'] > both['_cump24']).sum())
    empeoro = int((both['_cump25'] < both['_cump24']).sum())
    igual = int((both['_cump25'] == both['_cump24']).sum())

    # --- presupuesto por dependencia (total periodo) ---
    dep_budget_rows = []
    for dep, g in sub.groupby('_dep_norm'):
        tot = float(g['_total_periodo'].sum())
        if tot <= 0: continue
        dep_budget_rows.append({'nombre': dep, 'total': round(tot/1e6,1), 'n': len(g)})
    dep_budget_rows.sort(key=lambda r: -r['total'])

    # --- productos con presupuesto y avance (para dispersion) ---
    productos = []
    for _, r in sub.iterrows():
        cump_act = r['_cump_actual']
        productos.append({
            'programa': None if pd.isna(r[PROGRAMA]) else str(r[PROGRAMA]),
            'producto': None if pd.isna(r[PRODUCTO]) else str(r[PRODUCTO]),
            'dependencia': None if pd.isna(r['_dep_norm']) else str(r['_dep_norm']),
            'sector': None if pd.isna(r[SECTOR]) else str(r[SECTOR]),
            'linea': None if pd.isna(r[LINEA]) else str(r[LINEA]),
            'cump24': None if pd.isna(r['_cump24']) else round(float(r['_cump24'])*100,1),
            'cump25': None if pd.isna(r['_cump25']) else round(float(r['_cump25'])*100,1),
            'cump_actual': None if pd.isna(cump_act) else round(float(min(cump_act,3.0))*100,1),
            'presupuesto': round(float(r['_total_periodo'])/1e6,1) if not pd.isna(r['_total_periodo']) else 0,
        })

    return {
        'n_productos': n,
        'cump_2024_promedio': mean_capped('_cump24_capped'),
        'cump_2025_promedio': mean_capped('_cump25_capped'),
        'n_con_dato_2024': int(sub['_cump24'].notna().sum()),
        'n_con_dato_2025': int(sub['_cump25'].notna().sum()),
        'semaforo': {'cumplida':cumplida,'progreso':progreso,'rezagada':rezagada,'sin_dato':sin_dato},
        'sectores': [{'nombre':s,'cumplimiento':c,'n':nn} for s,c,nn in sector_rows],
        'dependencias': [{'nombre':d,'cumplimiento':c,'n':nn} for d,c,nn in dep_rows],
        'presupuesto': budget,
        'ods': ods_counter,
        'top_rezago': top_rezago,
        'top_best': top_best,
        'comparativo_sectores': comp_rows,
        'comparativo_conteo': {'mejoro': mejoro, 'empeoro': empeoro, 'igual': igual, 'n_con_ambos': len(both)},
        'presupuesto_dependencia': dep_budget_rows,
        'productos': productos,
        'n_lineas': int(sub[LINEA].nunique()),
        'n_sectores': int(sub[SECTOR].nunique()),
        'n_dependencias': int(sub['_dep_norm'].nunique()),
    }

payload = {}
payload['lineas_order'] = sorted([l for l in df[LINEA].dropna().unique()])
payload['by_linea'] = {'__ALL__': subset_agg(df)}
for linea in payload['lineas_order']:
    payload['by_linea'][linea] = subset_agg(df[df[LINEA]==linea])

# resumen fijo por linea estrategica (siempre completo, no depende del filtro)
resumen_lineas = []
for linea, g in df.groupby(LINEA):
    v24 = g['_cump24_capped'].dropna(); v25 = g['_cump25_capped'].dropna()
    resumen_lineas.append({
        'nombre': linea,
        'cump24': round(float(v24.mean())*100,1) if len(v24) else None,
        'cump25': round(float(v25.mean())*100,1) if len(v25) else None,
        'n': len(g),
        'presupuesto_total': round(float(g['_total_periodo'].sum())/1e6, 1),
    })
resumen_lineas.sort(key=lambda r: -r['n'])
payload['resumen_lineas'] = resumen_lineas

with open('payload.json','w',encoding='utf-8') as f:
    json.dump(payload, f, ensure_ascii=False)

print("OK", len(df))
print("resumen_lineas:", payload['resumen_lineas'])
print("dep budget top3 ALL:", payload['by_linea']['__ALL__']['presupuesto_dependencia'][:3])

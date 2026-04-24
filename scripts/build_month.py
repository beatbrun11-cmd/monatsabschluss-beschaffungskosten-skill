#!/usr/bin/env python3
"""
Monuit — Monatlicher Beschaffungskosten-Abschluss
Erstellt neuen Monatstab aus WooCommerce-Export mit EP-Zuordnung.

Usage:
    python build_month.py <stammdatei.xlsx> <orders_export.xlsx> <monat> <jahr> [--ep-overrides ep.json] [--output output.xlsx]

Beispiel:
    python build_month.py Beschaffungskosten_v14.xlsx orders-2026-02-03.xlsx Feb 26
    python build_month.py Beschaffungskosten_v14.xlsx orders.xlsx Mar 26 --ep-overrides ep_mar.json

EP-Overrides JSON Format:
    {
        "sku_overrides": {"16771": 3.80, "13948": 2.65},
        "name_overrides": {"Kosmetiktücher Venardo": 24.00},
        "sku_remaps": {"31637": "41316"},
        "morker_ep": 2.6505
    }
"""
import argparse
import json
import sys
import shutil
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

MONTH_NAMES = {
    'Jan': "Januar", 'Feb': "Februar", 'Mar': "März", 'Apr': "April",
    'Mai': "Mai", 'Jun': "Juni", 'Jul': "Juli", 'Aug': "August",
    'Sep': "September", 'Okt': "Oktober", 'Nov': "November", 'Dez': "Dezember"
}
MONTH_SHORT_DE = {
    'Jan': "JAN", 'Feb': "FEB", 'Mar': "MÄR", 'Apr': "APR",
    'Mai': "MAI", 'Jun': "JUN", 'Jul': "JUL", 'Aug': "AUG",
    'Sep': "SEP", 'Okt': "OKT", 'Nov': "NOV", 'Dez': "DEZ"
}


def build_basis_preise_lookup(wb):
    """Weighted average DAP from Basis Preise Netto Chargebestan."""
    ws = wb["Basis Preise Netto Chargebestan"]
    lookup = {}
    for row in range(3, ws.max_row + 1):
        sku = str(ws.cell(row=row, column=1).value or "").strip()
        dap = ws.cell(row=row, column=23).value
        bestand = ws.cell(row=row, column=6).value or 0
        if sku and dap and dap > 0:
            if sku not in lookup:
                lookup[sku] = []
            lookup[sku].append({'dap': dap, 'bestand': bestand})
    # Calculate weighted averages
    result = {}
    for sku, entries in lookup.items():
        total_b = sum(e['bestand'] for e in entries)
        if total_b > 0:
            result[sku] = sum(e['dap'] * e['bestand'] for e in entries) / total_b
        else:
            result[sku] = entries[0]['dap']
    return result


def build_zusatzprod_lookup(wb):
    """EP lookup from BasisPreis von Zusatzprod (by SKU and name)."""
    ws = wb["BasisPreis von Zusatzprod"]
    by_sku = {}
    by_name = {}
    for row in range(4, ws.max_row + 1):
        sku = ws.cell(row=row, column=1).value
        name = ws.cell(row=row, column=2).value
        ep = ws.cell(row=row, column=3).value
        if sku and ep:
            by_sku[str(sku)] = ep
        if name and ep:
            by_name[name.strip().lower()] = ep
    return by_sku, by_name


def get_ep(sku, name, lastname, basis_dap, zusatz_sku, zusatz_name, sku_remaps, sku_overrides, name_overrides, morker_ep):
    """Resolve EP for a single order line."""
    sku = str(sku) if pd.notna(sku) else ""
    name = str(name) if pd.notna(name) else ""
    lastname = str(lastname) if pd.notna(lastname) else ""

    # Manual overrides first
    if sku in sku_overrides:
        return sku_overrides[sku]
    for pattern, ep in name_overrides.items():
        if pattern.lower() in name.lower():
            return ep

    # SKU remap
    lookup_sku = sku_remaps.get(sku, sku)

    # 1. Basis Preise
    if lookup_sku in basis_dap:
        return basis_dap[lookup_sku]

    # 2. Zusatzprod by SKU
    if sku in zusatz_sku:
        return zusatz_sku[sku]

    # 3. Zusatzprod by name
    name_lower = name.lower()
    for zname, zep in zusatz_name.items():
        if zname in name_lower or name_lower in zname:
            return zep

    # 4. Special cases
    if 'muster' in name_lower or 'brochure' in name_lower:
        return 0.01
    if 'rker' in lastname.lower() and morker_ep:
        return morker_ep

    return None


def find_last_kosten_tab(wb):
    """Find the most recent Kosten tab."""
    kosten_tabs = [s for s in wb.sheetnames if s.startswith('Kosten') and "'" in s]
    return kosten_tabs[-1] if kosten_tabs else None


def find_uebersicht_next_row(wb):
    """Find next empty row in ÜBERSICHT."""
    ws = wb["ÜBERSICHT"]
    for row in range(3, ws.max_row + 10):
        if ws.cell(row=row, column=2).value is None:
            return row
    return ws.max_row + 1


def build_month(stammdatei, orders_file, monat, jahr, ep_overrides=None, output=None):
    ep_overrides = ep_overrides or {}
    sku_remaps = ep_overrides.get('sku_remaps', {})
    sku_overrides = ep_overrides.get('sku_overrides', {})
    name_overrides = ep_overrides.get('name_overrides', {})
    morker_ep = ep_overrides.get('morker_ep', None)

    output = output or f"output_{monat}{jahr}.xlsx"
    shutil.copy(stammdatei, output)

    # Build lookups
    wb_data = openpyxl.load_workbook(stammdatei, data_only=True)
    basis_dap = build_basis_preise_lookup(wb_data)
    zusatz_sku, zusatz_name = build_zusatzprod_lookup(wb_data)

    # Read previous Kosten tab
    last_kosten = find_last_kosten_tab(wb_data)
    kosten_rows = []
    if last_kosten:
        ws_k = wb_data[last_kosten]
        for row in range(2, ws_k.max_row + 1):
            kosten_rows.append([ws_k.cell(row=row, column=c).value for c in range(1, 7)])
    wb_data.close()

    # Read orders
    df = pd.read_excel(orders_file)
    woo_headers = list(df.columns)

    # Open for editing
    wb = openpyxl.load_workbook(output)

    # === Order Tab ===
    tab_name = f"{monat}'{jahr}_Orders"
    ws = wb.create_sheet(tab_name)

    all_headers = woo_headers + ['EP', 'Marge', 'Umsatz', 'Marge2']
    hfont = Font(bold=True, size=10, name='Arial')
    hfill = PatternFill('solid', fgColor='D9E1F2')
    dfont = Font(size=10, name='Arial')

    # Row 2: headers
    for ci, h in enumerate(all_headers, 1):
        c = ws.cell(row=2, column=ci, value=h)
        c.font = hfont
        c.fill = hfill
        c.alignment = Alignment(horizontal='center')

    qty_col = woo_headers.index('Quantity') + 1
    cost_col = woo_headers.index('Item Cost') + 1
    ep_col = len(woo_headers) + 1
    marge_col = ep_col + 1
    umsatz_col = ep_col + 2
    marge2_col = ep_col + 3

    qty_l = get_column_letter(qty_col)
    cost_l = get_column_letter(cost_col)
    ep_l = get_column_letter(ep_col)
    marge_l = get_column_letter(marge_col)
    umsatz_l = get_column_letter(umsatz_col)

    missing = []
    for ri, (_, rd) in enumerate(df.iterrows(), start=3):
        for ci, col in enumerate(woo_headers, 1):
            val = rd[col]
            ws.cell(row=ri, column=ci, value=None if pd.isna(val) else val).font = dfont

        sku = rd.get('SKU', '')
        name = rd.get('Item Name', '')
        ln = rd.get('Last Name (Billing)', '')
        ep = get_ep(sku, name, ln, basis_dap, zusatz_sku, zusatz_name,
                    sku_remaps, sku_overrides, name_overrides, morker_ep)

        if ep is None:
            missing.append({'row': ri, 'sku': str(sku), 'name': str(name),
                           'qty': rd.get('Quantity', 0), 'vk': rd.get('Item Cost', 0)})
            ep = 0

        ws.cell(row=ri, column=ep_col, value=round(ep, 4)).font = dfont
        ws.cell(row=ri, column=ep_col).number_format = '#,##0.0000'
        ws.cell(row=ri, column=marge_col, value=f'=({cost_l}{ri}-{ep_l}{ri})*{qty_l}{ri}').font = dfont
        ws.cell(row=ri, column=marge_col).number_format = '#,##0.00'
        ws.cell(row=ri, column=umsatz_col, value=f'={cost_l}{ri}*{qty_l}{ri}').font = dfont
        ws.cell(row=ri, column=umsatz_col).number_format = '#,##0.00'
        ws.cell(row=ri, column=marge2_col, value=f'=IF({umsatz_l}{ri}=0,0,{marge_l}{ri}/{umsatz_l}{ri})').font = dfont
        ws.cell(row=ri, column=marge2_col).number_format = '0.00%'

    last_row = 2 + len(df)

    # Row 1 summary
    ws.cell(row=1, column=marge_col, value=f'=SUM({marge_l}3:{marge_l}{last_row})')
    ws.cell(row=1, column=marge_col).font = Font(bold=True, size=10, name='Arial')
    ws.cell(row=1, column=marge_col).number_format = '#,##0.00'
    ws.cell(row=1, column=umsatz_col, value=f'=SUM({umsatz_l}3:{umsatz_l}{last_row})')
    ws.cell(row=1, column=umsatz_col).font = Font(bold=True, size=10, name='Arial')
    ws.cell(row=1, column=umsatz_col).number_format = '#,##0.00'

    # Column widths
    ws.column_dimensions['A'].width = 12
    ws.column_dimensions['C'].width = 18
    ws.column_dimensions['G'].width = 30
    ws.column_dimensions[get_column_letter(32)].width = 50
    ws.column_dimensions[get_column_letter(ep_col)].width = 12
    ws.column_dimensions[get_column_letter(marge_col)].width = 14
    ws.column_dimensions[get_column_letter(umsatz_col)].width = 14

    # === Kosten Tab ===
    monat_upper = MONTH_SHORT_DE.get(monat, monat.upper())
    kosten_name = f"Kosten {monat_upper}'{jahr}"
    ws_k = wb.create_sheet(kosten_name)

    # Row 1: SUM
    last_k = len(kosten_rows) + 1 if kosten_rows else 33
    ws_k.cell(row=1, column=4, value=f'=SUM(D3:D{last_k})')
    ws_k.cell(row=1, column=4).font = Font(bold=True, size=10, name='Arial')
    ws_k.cell(row=1, column=4).number_format = '#,##0.00'

    for ri, row_data in enumerate(kosten_rows, start=2):
        for ci, val in enumerate(row_data, 1):
            c = ws_k.cell(row=ri, column=ci, value=val)
            c.font = hfont if ri == 2 else dfont
            if ri == 2:
                c.fill = hfill
            if ci == 4 and ri > 2:
                c.number_format = '#,##0.00'

    # Mark placeholders
    for ri in range(3, ws_k.max_row + 1):
        name = ws_k.cell(row=ri, column=2).value
        if name and ('SVZ' in str(name) or 'Lohn' == str(name).strip()):
            ws_k.cell(row=ri, column=6, value='*Platzhalter')
            ws_k.cell(row=ri, column=6).font = Font(italic=True, size=10, color='808080')

    ws_k.column_dimensions['B'].width = 25
    ws_k.column_dimensions['C'].width = 30
    ws_k.column_dimensions['D'].width = 14

    # === ÜBERSICHT ===
    ws_u = wb["ÜBERSICHT"]
    r = find_uebersicht_next_row(wb)
    monat_full = MONTH_NAMES.get(monat, monat)
    label = f"{monat_full}'{jahr}"

    # Escape single quotes for sheet references
    tab_esc = tab_name.replace("'", "''")
    kosten_esc = kosten_name.replace("'", "''")

    ws_u.cell(row=r, column=2, value=label).font = dfont
    ws_u.cell(row=r, column=3, value=f"='{tab_esc}'!{umsatz_l}1")
    ws_u.cell(row=r, column=3).number_format = '#,##0.00'
    ws_u.cell(row=r, column=4, value=f"='{tab_esc}'!{marge_l}1")
    ws_u.cell(row=r, column=4).number_format = '#,##0.00'
    ws_u.cell(row=r, column=5, value=f'=IF(C{r}=0,0,D{r}/C{r})')
    ws_u.cell(row=r, column=5).number_format = '0.00%'
    ws_u.cell(row=r, column=6, value=f"='{kosten_esc}'!D1")
    ws_u.cell(row=r, column=6).number_format = '#,##0.00'
    ws_u.cell(row=r, column=7, value=f'=D{r}-F{r}')
    ws_u.cell(row=r, column=7).number_format = '#,##0.00'
    ws_u.cell(row=r, column=8, value=f'=IF(C{r}=0,0,G{r}/C{r})')
    ws_u.cell(row=r, column=8).number_format = '0.00%'
    ws_u.cell(row=r, column=9, value='SVZ + Lohn = Platzhalter')
    ws_u.cell(row=r, column=9).font = Font(italic=True, size=10, color='808080')

    wb.save(output)

    # Report
    print(json.dumps({
        'status': 'ok' if not missing else 'missing_eps',
        'output': output,
        'tab_orders': tab_name,
        'tab_kosten': kosten_name,
        'rows': len(df),
        'missing_eps': missing,
        'uebersicht_row': r
    }, indent=2, default=str))

    return missing


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Monuit Monatsabschluss')
    parser.add_argument('stammdatei', help='Stammdatei (.xlsx)')
    parser.add_argument('orders', help='WooCommerce Order-Export (.xlsx)')
    parser.add_argument('monat', help='Monat (Jan/Feb/Mar/...)')
    parser.add_argument('jahr', help='Jahr (2-stellig, z.B. 26)')
    parser.add_argument('--ep-overrides', help='JSON mit EP-Overrides')
    parser.add_argument('--output', help='Output-Datei')
    args = parser.parse_args()

    overrides = {}
    if args.ep_overrides:
        with open(args.ep_overrides) as f:
            overrides = json.load(f)

    build_month(args.stammdatei, args.orders, args.monat, args.jahr, overrides, args.output)

# Dateistruktur — Beschaffungskosten und rollende Kosten

## Tabs in der Stammdatei

| Tab | Zweck |
|-----|-------|
| ÜBERSICHT | Monatliche P&L-Zusammenfassung |
| Kosten {MON}'{JJ} | Monatliche Fixkosten (pro Monat ein Tab) |
| Kosten Generel | Allgemeine Kostenreferenz |
| PV_Kosten | Pivot Kosten |
| Basis Preise Netto Chargebestan | Lagerartikel mit DAP-Kalkulation (EXW→DAP) |
| BasisPreis von Zusatzprod | Direktversand-Artikel mit EP |
| {Mon}{JJ}_Orders | WooCommerce-Bestelldaten pro Monat |
| PV_{Mon} | Pivot-Tabelle pro Monat |

## ÜBERSICHT Tab (ab Row 2)

| Spalte | Inhalt | Formel |
|--------|--------|--------|
| B (2) | Monat | Text: z.B. "Januar'26" |
| C (3) | Umsatz | `='Tab'!AN1` |
| D (4) | Brutto Margin CHF | `='Tab'!AM1` |
| E (5) | Brutto Margin % | `=IF(C{r}=0,0,D{r}/C{r})` |
| F (6) | Kosten | `='KostenTab'!D1` |
| G (7) | Netto Margin CHF | `=D{r}-F{r}` |
| H (8) | Netto Margin % | `=IF(C{r}=0,0,G{r}/C{r})` |
| I (9) | Kommentar | Text |

Row 2 = Headers, Row 3 = Nov'25, Row 4 = Dez'25, Row 5+ = folgende Monate

## Order Tab Struktur

**Row 1**: Summary-Zeile (nur Marge- und Umsatz-Totals)
**Row 2**: Headers
**Row 3+**: Daten

### WooCommerce-Spalten (1-37)

| Col | Header |
|-----|--------|
| 1 | Order Number |
| 2 | Order Status |
| 3 | Order Date |
| 4 | Customer Note |
| 5 | First Name (Billing) |
| 6 | Last Name (Billing) |
| 7 | Company (Billing) |
| 8-14 | Adresse, PLZ, Land, Email, Phone (Billing) |
| 15-21 | Shipping-Adresse |
| 22 | Shipping Method Title |
| 23 | Payment Method Title |
| 24 | Cart Discount Amount |
| 25 | Order Subtotal Amount |
| 26 | Order Shipping Amount |
| 27 | Order Refund Amount |
| 28 | Order Total Amount |
| 29 | Order Total Tax Amount |
| 30 | Item # |
| 31 | SKU |
| 32 | Item Name |
| 33 | Quantity |
| 34 | Item Cost (= VK pro Stück) |
| 35 | Coupon Code |
| 36 | Discount Amount |
| 37 | Discount Amount Tax |

### Berechnete Spalten (38-41)

| Col | Header | Formel |
|-----|--------|--------|
| 38 (AL) | EP | Hardcoded Wert (aus Lookup) |
| 39 (AM) | Marge | `=(AH{r}-AL{r})*AG{r}` = (Item Cost - EP) × Quantity |
| 40 (AN) | Umsatz | `=AH{r}*AG{r}` = Item Cost × Quantity |
| 41 (AO) | Marge2 | `=IF(AN{r}=0,0,AM{r}/AN{r})` = Marge / Umsatz |

### Summary Row (Row 1)

| Col | Formel |
|-----|--------|
| 39 (AM) | `=SUM(AM3:AM{last})` |
| 40 (AN) | `=SUM(AN3:AN{last})` |

## Kosten Tab Struktur

**Row 1**: `=SUM(D3:D{last})` in Spalte D
**Row 2**: Headers: Was, Was Zusatz, betrag, periode
**Row 3+**: Kostenpositionen

### Typische Kostenpositionen (Stand Dez'25)

| Position | Kategorie | Betrag (ca.) | Hinweis |
|----------|-----------|-------------|---------|
| Klara | Lizenz | 70 | |
| Bexio | Lizenz | 37.83 | |
| Hubspot | Lizenz | 21.17 | |
| Aircall | Telefon Lizenz | 419.75 | |
| Microsoft | Lizenz | 171.24 | |
| Calendly | Lizenz | 45 | |
| Zoom | Lizenz | 16 | |
| OpenAI | Lizenz | 23 | |
| Zapier | Lizenz | 24 | |
| Jumpshare | Lizenz | 24 | |
| Miete Uraniastrasse | Miete Büro | 3'150 | |
| Miete Luzern | Miete Büro | 66.67 | |
| Lohn | Lohntotal | 27'999 | **Platzhalter** — User anpassen |
| Lohn Provision ANTEIL | | 869.50 | |
| Farrukh | Freelancer IT | 480 | |
| Wasserspender | | 111 | |
| SVZ | Lager & Transport | 8'500 | **Platzhalter** — Rechnung kommt Mitte Folgemonat |
| AXA BVG | BVG | 2'473.50 | |
| AXA UVG | UVG | 477 | |
| Büro Reinigung | Büro NK | 474.30 | |
| Internet Sunrise | Büro NK | 100.90 | |
| Mobile Sunrise | Personal NK | 73.65 | |
| Buchführung Maurii | Buchhaltung Extern | 371.83 | |
| Horego | Platformgebühr | 91.67 | |

## Basis Preise Netto Chargebestan

| Col | Inhalt |
|-----|--------|
| A (1) | Artikel Nr (SKU) |
| B (2) | Artikel Bezeichnung |
| F (6) | Bestand |
| K (11) | EXW_USD |
| L (12) | Currency |
| M (13) | Ex. Rate FX/CHF |
| N (14) | EXW_CHF |
| O (15) | Transport |
| P (16) | Zoll |
| Q (17) | Ein-/Auslagerung |
| R (18) | Transport zu Endekunde |
| U (21) | Lagerkosten |
| V (22) | Total (inkl. Lagerkosten) |
| W (23) | **Total DAP** (= EP, ohne Lagerkosten) |

## BasisPreis von Zusatzprod

| Col | Inhalt |
|-----|--------|
| A (1) | SKU (oft leer bei Zusatzartikeln) |
| B (2) | Item Name |
| C (3) | EP (Einkaufspreis) |

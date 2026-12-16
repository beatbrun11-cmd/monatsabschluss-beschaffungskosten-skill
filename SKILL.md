---
name: monatsabschluss-beschaffungskosten
description: "Monatliche Beschaffungskosten- und Margenanalyse für Monuit. Erstellt aus einem WooCommerce-Order-Export (.xlsx) einen neuen Monatstab mit EP-Zuordnung, Margenberechnung, Kostentab und ÜBERSICHT-Update. Trigger: Wenn der User einen neuen Monats-Order-Export hochlädt und den Monatsabschluss / die Beschaffungskosten / rollende Kosten berechnen will, oder wenn Begriffe wie 'Monatsbericht', 'Beschaffungskosten', 'Januar/Februar/etc. Orders', 'EP-Zuordnung', 'Margenberechnung' fallen. Benötigt zwei Dateien: (1) die Stammdatei 'Beschaffungskosten_und_rollende_Kosten' (.xlsx) und (2) den WooCommerce-Order-Export des neuen Monats."
---

# Monatlicher Beschaffungskosten-Abschluss — Monuit

## Übersicht

Monatlicher Workflow zur Berechnung von Umsatz, Brutto-Marge, Kosten und Netto-Marge aus WooCommerce-Bestelldaten. Ergebnis: Neuer Monatstab in der Stammdatei mit vollständiger EP-Zuordnung und Formeln.

## Benötigte Dateien

1. **Stammdatei**: `Beschaffungskosten_und_rollende_Kosten_*.xlsx` — enthält ÜBERSICHT, Kosten-Tabs, Basis Preise, Zusatzprodukte
2. **Order-Export**: WooCommerce-Export des neuen Monats (.xlsx)

## Workflow

### Schritt 1: Stammdatei analysieren
- Tab `Basis Preise Netto Chargebestan` lesen → EP-Lookup (gewichteter Durchschnitt DAP nach Bestand)
- Tab `BasisPreis von Zusatzprod` lesen → EP-Lookup (Direktversand-Artikel)
- Vorherigen Kosten-Tab lesen → Kostenstruktur als Vorlage
- `ÜBERSICHT` lesen → nächste freie Zeile identifizieren
- Siehe `references/ep-mapping-rules.md` für vollständige EP-Zuordnungslogik

### Schritt 2: Order-Export analysieren
- Alle SKUs extrahieren und gegen EP-Lookups prüfen
- Fehlende EPs identifizieren und dem User als Tabelle präsentieren
- **Kategorisieren**: Lagerartikel (→ Basis Preise), Direktversand (→ Zusatzprod), Musterboxen (EP=0.01), Bulk/Sonderpreise

### Schritt 3: Fehlende EPs beim User abfragen
- Pro fehlendem SKU: Artikelname, Menge, VK anzeigen
- Fragen ob: gleicher DAP wie verwandte Grösse, neuer Zusatzprod-Eintrag, oder Sonderpreis
- **Nicht weitermachen** bis alle EPs zugeordnet sind — ohne vollständige EPs ist die Marge wertlos

### Schritt 4: Monatstab erstellen
- Siehe `references/file-structure.md` für exakte Tab- und Spaltenstruktur
- Script `scripts/build_month.py` enthält die Kernlogik
- Tab-Name: `{Mon}'{JJ}_Orders` (z.B. `Jan'26_Orders`)
- Row 1: Summary-Formeln (Marge total, Umsatz total)
- Row 2: Headers (37 WooCommerce-Spalten + EP, Marge, Umsatz, Marge2)
- Row 3+: Daten mit EP-Werten und Excel-Formeln

### Schritt 5: Kostentab erstellen
- Tab-Name: `Kosten {MON}'{JJ}` (z.B. `Kosten JAN'26`)
- Vormonat kopieren, Beträge übernehmen
- **SVZ** und **Lohn** als Platzhalter markieren (Kommentar in Spalte F)
- Row 1: `=SUM(D3:D{last_row})` Formel

### Schritt 6: ÜBERSICHT aktualisieren
- Neue Zeile mit Formeln die auf die neuen Tabs verweisen:
  - Umsatz → `='Tab'!AN1`
  - Brutto Margin → `='Tab'!AM1`
  - Brutto Margin % → `=IF(C{r}=0,0,D{r}/C{r})`
  - Kosten → `='KostenTab'!D1`
  - Netto Margin → `=D{r}-F{r}`
  - Netto Margin % → `=IF(C{r}=0,0,G{r}/C{r})`
  - Kommentar: Platzhalter-Hinweis

### Schritt 7: Recalc und Verifizierung
- `python /mnt/skills/public/xlsx/scripts/recalc.py output.xlsx` ausführen
- Fehler nur im neuen Tab prüfen (bestehende Tabs können vorbestehende Fehler haben)
- Zusammenfassung dem User präsentieren: Umsatz, Brutto Marge %, Kosten, Netto Marge %

## Wichtige Regeln

- **Sprache**: Deutsch mit korrekten Umlauten
- **Kommunikation**: Direkt, effizient, keine langen Erklärungen
- **EP-Zuordnung**: Basis Preise hat Vorrang vor Zusatzprod. Beide prüfen.
- **Mörker-Orders**: Last Name "Mörker" = Bulk-Transaktionspreise, EP manuell beim User erfragen
- **Grossbestellungen ab CHF 10'000 Bestellwert** (Beat, 16.12.2026): bei jedem Monatsabschluss jede einzeln kurz auf einen individuellen EP prüfen, bevor die Marge gilt, auch wenn schon ein EP zugeordnet ist. Die Preisliste kennt nur den Normalpreis; Sonderpreise für grosse Mengen stehen nur in der Lieferanten-Mail und auf der Rechnung. Vorgehen: Postfach info@monuite.ch nach Mails des Lieferanten rund um das Bestelldatum durchsuchen (nach Absender, nicht nach Produktname), Rechnung oder Auftragsbestätigung mit denselben Mengen lesen, Fracht einrechnen, belegten EP als Sonder-EP der Bestellung setzen und den Beleg notieren. Anlass: Nov 2026, Bestellung #19937 (58'212 CHF Nitrylex), Liste 2.32 CHF, belegt 1.89 EUR; die Monatsmarge stand bei 22,9 % statt 30,8 %.
- **Rahmenverträge und Abrufe** (profitability.monuite.ch, seit 16.12.2026): Vor dem Schliessen muss der Status-Tab «Rahmenverträge» ohne Warnung sein, sonst verweigert die App den Abschluss. Neuer Vertrag (Shop-Status «Abrufbestellung»): mit Beat klären, ob er als Ganzes fakturiert ist (dann zählt der Vertrag, die Abrufe sind neutral) oder je Abruf (dann zählen die Abrufe). Gemeldete Abruf-Kandidaten (Bestellung ohne Warenwert mit Artikel eines gebuchten Vertrags) dem Vertrag zuordnen oder als «kein Abruf» einstufen. Einstufung über `PUT /api/framework/contract/{wc_order_id}` bzw. `PUT /api/framework/calloff/{wc_order_id}`; Details in der CLAUDE.md des Repos. Anlass: Vertrag #19607 (29'500 CHF, vorausbezahlt) fehlte im August, seine Gratis-Abrufe trugen Wareneinsatz.
- **Musterboxen/Brochuren**: VK = 0, EP = 0.01
- **Neue Artikel ohne SKU**: Über Item Name in Zusatzprod-Tab matchen
- **Formeln statt Hardcodes**: Marge, Umsatz, Marge2 immer als Excel-Formeln
- **EUR→CHF Konvertierungen**: User gibt Format "EUR x * rate = CHF", berechnen und speichern

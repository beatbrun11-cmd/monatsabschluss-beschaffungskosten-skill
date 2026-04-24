# EP-Zuordnungsregeln (Einstandspreis)

## Lookup-Hierarchie (in dieser Reihenfolge)

### 1. SKU-Remap prüfen
Manche Artikel haben im WooCommerce-Export eine andere SKU als im Basis Preise Tab.
Bekannte Remaps (wachsende Liste, User fragen bei Unstimmigkeiten):
- `31637` → `41316` (Strong Light Blue Medium)
- `31638-1` → `41317` (Strong Light Blue Large)
- `31639-1` → `41318` (Strong Light Blue Extra Large)

### 2. Basis Preise Netto Chargebestan (Lagerartikel)
- Spalte A (1): Artikel Nr / SKU
- Spalte B (2): Artikel Bezeichnung
- Spalte F (6): Bestand
- Spalte W (23): Total DAP (= Einstandspreis)
- **Gewichteter Durchschnitt**: Bei mehreren Chargen pro SKU → `sum(DAP × Bestand) / sum(Bestand)`
- Nur Einträge mit DAP > 0 verwenden
- Einträge ohne Bestand (None/0): DAP direkt übernehmen (erste Charge)

### 3. BasisPreis von Zusatzprod (Direktversand / Streckengeschäft)
- Spalte A (1): SKU
- Spalte B (2): Item Name
- Spalte C (3): EP (Average of EP)
- Lookup zuerst über SKU, dann über Item Name (case-insensitive contains-Match)
- Viele Einträge haben keine SKU → nur Name-Match möglich

### 4. Sonderfälle
| Bedingung | EP-Regel |
|-----------|----------|
| Item Name enthält "Muster" oder "Brochure" | EP = 0.01 |
| Last Name (Billing) enthält "Mörker" | Bulk-Transaktionspreis, User fragen |
| SKU leer + Name-Match in Zusatzprod | EP aus Zusatzprod (Name-Match) |
| Artikel fehlt in beiden Tabs | User nach EP fragen, in Zusatzprod aufnehmen |

### 5. Fehlende EPs — Vorgehen
- **Kernprodukte (hohe Mengen)**: Sofort beim User nachfragen. Vorschlagen: gleicher DAP wie verwandte Grösse derselben Produktlinie
- **Direktversand-Artikel**: User nach Einkaufspreis ab Lieferant fragen, in Zusatzprod-Tab aufnehmen
- **EUR-Preise**: User gibt oft Format "EUR X * 0.95 = CHF" → berechnen und CHF-Wert verwenden

## Neue Artikel einfügen
- Lagerartikel → User fügt Charge in Basis Preise Tab ein (mit EXW, Transport, Zoll etc.)
- Direktversand → Claude kann in Zusatzprod-Tab einfügen (SKU, Name, EP)
- Immer prüfen ob Artikel schon unter anderem Namen/SKU existiert

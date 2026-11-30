"""PDF der Treppe und der Werte des großen Graphen (nur auf Klick erzeugt). fpdf2 mit Kernschrift: nur Latin-1."""

from fpdf import FPDF

import ewv_constants as C
from ewv_scenario import LETTERS
from ewv_texte import fmt, fmt_half

_ERSATZ = {"„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'", "’": "'", "–": "-", "—": "-", "…": "...", "≥": ">=", "≤": "<=",
           "→": "->", "Σ": "Summe", "√": "Wurzel ", "₀": "0", "₁": "1", "**": ""}


def latin1(text: str) -> str:
    """Zeichen außerhalb von Latin-1 ersetzen; was dann noch fehlt, wäre ein Fehler im Aufrufer."""
    for old, new in _ERSATZ.items():
        text = text.replace(old, new)
    return text.encode("latin-1").decode("latin-1")


def _table(pdf, widths, rows, header):
    pdf.set_font("Helvetica", "B", 9)
    for w, h in zip(widths, header):
        pdf.cell(w, 6, latin1(h), border=1, align="C")
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for row in rows:
        for w, value in zip(widths, row):
            pdf.cell(w, 5.5, latin1(str(value)), border=1, align="C")
        pdf.ln()


def build_pdf(small, kind: str, order: str, tie: str, verdict: str, large, family: str, labels: dict, seed: int) -> bytes:
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    def line(text, size=10, style="", gap=0.0):
        pdf.set_font("Helvetica", style, size)
        pdf.multi_cell(0, size * 0.5, latin1(text), new_x="LMARGIN", new_y="NEXT")
        if gap:
            pdf.ln(gap)

    line("Aus dem Erwartungswert wird ein Verfahren", 15, "B", 2)
    line("Größter Schnitt: Knoten nacheinander festlegen, ohne dass der bedingte Erwartungswert fällt. Ausgedachte Graphen.", 9, "", 2)
    graph = small.graph
    line(f"Treppe: {C.SMALL_GRAPHS[kind]}, Folge {C.SMALL_ORDERS[order]}, bei Gleichstand {C.SMALL_TIES[tie]}, Zufalls-Seed {seed}. "
         f"n = {graph.n}, m = {graph.m}, Zusage m/2 = {fmt_half(graph.m)}.", 10, "", 1)
    rows = []
    for step, v in enumerate(small.run.order, start=1):
        c0, c1 = small.run.counts[step - 1]
        rows.append([step, LETTERS[v], c0, c1, small.run.sides[v], fmt_half(int(2 * small.stairs[step]))])
    _table(pdf, [18, 22, 18, 18, 22, 50], rows, ["Schritt", "Knoten", "c0", "c1", "Seite", "E[Schnitt | Festlegungen]"])
    pdf.ln(2)
    line(verdict, 10, "", 3)
    line(f"Großer Graph: {C.FAMILIES[family]}, n = {large.graph.n}, m = {large.m}, Seitenregel {C.TIES[large.tie]}.", 10, "B", 1)
    rows = [[labels[k], f"{fmt(100 * float(large.values[k]) / large.m)} %", fmt(large.passes[k])] for k in labels]
    _table(pdf, [90, 35, 45], rows, ["Verfahren", "geschnitten", "Durchgänge an Einträgen"])
    pdf.ln(2)
    line("Ein Durchgang = 2m gelesene Einträge der Nachbarschaftslisten. Die Wahl des nächsten Knotens bzw. Zugs ist nicht mitgezählt; "
         "die Tabu-Suche prüft zusätzlich in jedem Zug alle Knoten.", 8)
    return bytes(pdf.output())

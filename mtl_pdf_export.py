"""Kurzer PDF-Bericht je Reiter (fpdf2, Kernschrift Helvetica: Umlaute gehen, Gedankenstrich und Eurozeichen nicht). Nach dem Muster der Nachbar-Demo
puffer-entkopplung-demo."""

from fpdf import FPDF

ERSATZ = {"–": "-", "—": "-", "−": "-", "„": '"', "“": '"', "€": "EUR", "→": "->", "≥": ">=", "≤": "<=", "≈": "ca.", " ": " ", "…": "...", "·": "*"}
HINWEIS = ("Anwendungsbeispiel mit erfundenen Daten, keine Beratung. Die Zahlen gelten für dieses Modell: gesättigte serielle Linie, Blockieren nach der Bedienung, "
           "unabhängige Gamma-Zeiten.")


def pdf_text(text: str) -> str:
    """Auf den Zeichenvorrat der Kernschrift bringen und Markdown-Sterne entfernen."""
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    return text.replace("**", "").encode("latin-1", "replace").decode("latin-1")


def bericht(titel: str, einstellungen: list, kennzahlen: list, absaetze: list) -> bytes:
    """`einstellungen`, `kennzahlen`: Listen von (Name, Wert); `absaetze`: Texte (Verdikte)."""
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()

    def zeile(text, groesse=10, fett=False, hoehe=5.5):
        pdf.set_font("Helvetica", "B" if fett else "", groesse)
        pdf.multi_cell(0, hoehe, pdf_text(text), new_x="LMARGIN", new_y="NEXT")

    zeile(titel, 15, True, 8)
    for kopf, paare in (("Einstellungen", einstellungen), ("Kennzahlen", kennzahlen)):
        pdf.ln(2)
        zeile(kopf, 12, True, 7)
        for name, wert in paare:
            zeile(f"{name}: {wert}")
    pdf.ln(2)
    for text in absaetze:
        zeile(text)
        pdf.ln(1)
    pdf.ln(3)
    zeile(HINWEIS, 9)
    return bytes(pdf.output())

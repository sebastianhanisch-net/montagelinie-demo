"""PDF-Bericht: Zeichen außerhalb der Kernschrift werden ersetzt; die Verdikte aller Ansichten bleiben ohne Ersatzzeichen."""

import mtl_data as D
import mtl_evaluation as V
import mtl_experimente as E
import mtl_pdf_export as P


def test_pdf_text_ersetzt_zeichen_ausserhalb_der_kernschrift():
    assert P.pdf_text("≈ 97 – „ja“ −0,6 € **fett** a → b …") == 'ca. 97 - "ja" -0,6 EUR fett a -> b ...'
    assert P.pdf_text("Stillstände, Maß, Über, ± 5") == "Stillstände, Maß, Über, ± 5"


def test_verdikte_und_hinweis_ohne_ersatzzeichen(hand):
    kz = D.salbp_kennzahlen()
    a = E.abstimmung(hand, 10)
    texte = [V.verdict_regel(a, kz)[1], V.verdict_schranke(a, kz)[1], V.verdict_takt(E.taktrechnung(hand, 4), kz)[1],
             V.verdict_falle(E.ausgeglichen(3, 1.0, 0, 1))[1], V.verdict_hebel(E.hebel(hand, 10, 1.0, 1))[1],
             V.verdict_bowl(E.bowl_fall(5, 1.0, 0, 1))[1], V.verdict_lang(D.lang_zelle(1.0))[1], P.HINWEIS]
    for text in texte:
        assert "?" not in P.pdf_text(text), text
    pdf = P.bericht("Montagelinie", [("Takt", "10 min")], [("Optimum", "4 Stationen")], texte)
    assert pdf.startswith(b"%PDF") and len(pdf) > 1500

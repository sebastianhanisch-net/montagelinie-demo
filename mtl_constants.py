"""Konstanten: Regler-Grenzen, feste Annahmen, Rechenbudget, Farben und Presets."""

REITER = ("ausgleichen", "streuung", "bowl")
REITER_NAMEN = {"ausgleichen": "1 Ausgleichen", "streuung": "2 Streuung und Puffer", "bowl": "3 Bowl"}

# --- Reiter 1: Abstimmung -----------------------------------------------------------------------------------------------------------------
QUELLEN = ("zufall", "hand")
QUELLEN_NAMEN = {"zufall": "Zufalls-Instanz", "hand": "Handbeispiel (8 Schritte)"}
SCHRITTE_MIN, SCHRITTE_MAX, SCHRITTE_STANDARD = 10, 30, 30
ORDNUNGEN = (0.2, 0.3, 0.5, 0.8)
ORDNUNG_KLEINE_N = 20                       # Ordnungsstärke 0,2 nur bis zu dieser Schrittzahl (sonst zu viele abgeschlossene Mengen)
ORDNUNG_STANDARD = 0.5
ZEITART_STANDARD = "gleichverteilt"
SEED_MAX = 999999
SEED_STANDARD = 2
TAKT_MIN, TAKT_MAX, TAKT_STANDARD = 8, 120, 35
ZIELE = ("stationen", "takt")
ZIEL_NAMEN = {"stationen": "Stationen minimieren (Takt gegeben)", "takt": "Takt minimieren (Stationen gegeben)"}
STATIONEN_TAKT = (0,) + tuple(range(2, 16))   # 0 = so viele Stationen wie das Optimum zum Takt

HANDBEISPIEL_T = (3, 5, 4, 7, 5, 3, 4, 7)
HANDBEISPIEL_PRED = ((), (), (0,), (0, 1), (1,), (2, 3), (2,), (0, 3))
HANDBEISPIEL_TAKT = 10

# --- Reiter 2: Streuung und Puffer ------------------------------------------------------------------------------------------------------
LINIE_N_MIN, LINIE_N_MAX, LINIE_N_STANDARD = 2, 15, 5
CV_WERTE = (0.0, 0.25, 0.5, 1.0, 1.5)
CV_STANDARD = 1.0
PUFFER_WERTE = (0, 1, 2, 3)
SIMSEED_STANDARD = 1
CV_AUFGABE_WERTE = (0.0, 0.3, 1.0)
CV_AUFGABE_STANDARD = 1.0
AENDERUNGEN = ("regel", "platz_best", "platz_schlecht", "je_uebergang", "halbe_streuung")
AENDERUNG_NAMEN = {
    "regel": "Regel statt Optimum",
    "platz_best": "ein Pufferplatz, beste Stelle",
    "platz_schlecht": "ein Pufferplatz, schlechteste Stelle",
    "je_uebergang": "ein Platz je Übergang",
    "halbe_streuung": "Streuung je Arbeitsschritt halbiert",
}
AENDERUNG_STANDARD = "platz_best"

# Simulationslängen (Teile, davon Vorlauf; Wiederholungen). Rechenaufwand: Teile x Stationen x Wiederholungen
LINIE_TEILE, LINIE_VORLAUF, LINIE_WDH = 4000, 1000, 20        # höchstens 15 Stationen: 1,2 Mio. Zeiten
HEBEL_TEILE, HEBEL_VORLAUF, HEBEL_WDH = 2500, 700, 20         # höchstens 30 Schritte: 1,5 Mio. Zeiten je cv
ZEITSTRAHL_TEILE = 12

# --- Reiter 3: Bowl -----------------------------------------------------------------------------------------------------------------------
BOWL_N = (3, 4, 5, 6, 7, 8, 9, 15, 61)
BOWL_N_STANDARD = 5
BOWL_N_LANG = 61                            # nur vorgerechnet
BOWL_CV = (0.1, 0.25, 0.5, 1.0, 1.5)
BOWL_CV_STANDARD = 1.0
BOWL_B = (0, 1, 3)
UNWUCHT_GITTER = (-0.2, -0.15, -0.1, -0.05, 0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45)
UNWUCHT_STANDARD = 0.15
FORM_STANDARD = "gekruemmt"
BOWL_TEILE, BOWL_VORLAUF, BOWL_WDH = 3000, 750, 40           # die erste Hälfte der Wiederholungen wählt, die zweite bewertet
BRUECKE_FORMEN = ("bowl0.1", "bowl0.2")
BRUECKE_FORM_NAMEN = {"bowl0.1": "Zielprofil mit a = 0,1", "bowl0.2": "Zielprofil mit a = 0,2"}
BRUECKE_CV = (0.3, 1.0)
BRUECKE_B = (0, 1)

# --- Farben -------------------------------------------------------------------------------------------------------------------------------
COLOR_ARBEIT = "#2F6B65"
COLOR_WARTEN = "#b8b8b8"
COLOR_BLOCKIERT = "#d1664b"
COLOR_OPT = "#2F6B65"
COLOR_REGEL = "#4c78a8"
COLOR_LINE = "#4c78a8"
COLOR_BOWL = "#9a6fb0"
COLOR_OTHER = "rgba(150,150,150,0.55)"

# --- Presets (Reglerwerte aus mtl_presets.SETTING_SPECS; fehlende Werte sind Standardwerte) ----------------------------------------------------
PRESETS = {
    "Handbeispiel: 8 Schritte, Takt 10": {"reiter": "ausgleichen", "quelle": "hand", "takt": HANDBEISPIEL_TAKT},
    "Regel verfehlt das Optimum (30 Schritte)": {"reiter": "ausgleichen", "seed": 2, "takt": 35},
    "Schranke nicht erreichbar": {"reiter": "ausgleichen", "seed": 47, "takt": 35},
    "Ohne Streuung (Gegenfall)": {"reiter": "streuung", "cv": 0.0, "cv_aufgabe": 0.0, "aenderung": "platz_best", "seed": 2},
    "Starke Streuung, kein Puffer": {"reiter": "streuung", "cv": 1.5, "cv_aufgabe": 1.0, "puffer": 0, "seed": 2},
    "Ein Platz je Übergang": {"reiter": "streuung", "cv": 1.0, "puffer": 1, "aenderung": "je_uebergang", "seed": 2},
    "Bowl: fünf Stationen": {"reiter": "bowl", "bowl_n": 5, "bowl_cv": 1.0, "bowl_b": 0},
    "Lange Linie (Gegenfall, eingefroren)": {"reiter": "bowl", "bowl_n": BOWL_N_LANG, "bowl_cv": 1.0, "bowl_b": 0},
}
PRESET_HELP = {
    "Handbeispiel: 8 Schritte, Takt 10": "Acht Schritte von Hand nachrechenbar: Die drei Regeln brauchen je fünf Stationen, das Optimum vier.",
    "Regel verfehlt das Optimum (30 Schritte)": "Eine Zufalls-Instanz, bei der alle drei Regeln mehr Stationen brauchen als nötig.",
    "Schranke nicht erreichbar": "Die Untergrenze liegt unter dem Optimum; die Regeln treffen hier trotzdem das Optimum.",
    "Ohne Streuung (Gegenfall)": "Alle Zeiten fest: Der Takt ist die höchste Stationslast, Puffer ändern nichts.",
    "Starke Streuung, kein Puffer": "Gamma-Zeiten mit großer Streuung (cv 1,5), keine Pufferplätze.",
    "Ein Platz je Übergang": "Ein Pufferplatz an jedem Übergang, exponentielle Zeiten, fünf gleich belastete Stationen.",
    "Bowl: fünf Stationen": "Mitte leichter, Enden schwerer: fünf Stationen, exponentielle Zeiten, kein Puffer.",
    "Lange Linie (Gegenfall, eingefroren)": "61 Stationen, exponentielle Zeiten, vorgerechnet: Hier bringt die Bowl-Verteilung mehr als ein einzelner Pufferplatz.",
}

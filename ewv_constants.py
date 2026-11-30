"""Konstanten: Auswahlmöglichkeiten, Beschriftungen, Grenzen, feste Setzungen, Farben und Presets."""

# --------------------------------------------------------------------------- Treppe (kleiner Graph)
SMALL_GRAPHS = {"pfad4": "Pfad mit 4 Knoten", "fuenfeck": "Fünfeck", "wuerfel": "Würfel (8 Knoten, 12 Kanten)",
                "gitter24": "Gitter 2 × 4", "zufall": "Zufallsgraph mit 6 bis 10 Knoten"}
SMALL_N_MIN, SMALL_N_MAX, SMALL_N_DEFAULT = 6, 10, 8        # Zustandsrekursion über 3^n Teilbelegungen: bei n = 10 höchstens 59 049
DENSITY_MIN, DENSITY_MAX, DENSITY_DEFAULT, DENSITY_STEP = 20, 80, 40, 10
SMALL_ORDERS = {"nummern": "der Reihe nach (a, b, c …)", "zufall": "Zufall", "adaptiv": "adaptiv",
                "ungeschickt": "ungeschickt (schlechtestes Ende bei „Seite 0“)"}
SMALL_TIES = {"null": "Seite 0", "zufall": "Zufall"}
PATH_BAD_ORDER = (0, 3, 1, 2)                                 # a, d, b, c: eine der 6 schlechtesten Reihenfolgen des Pfads

# --------------------------------------------------------------------------- großer Graph (Experimente 1 und 2)
FAMILIES = {"grad4": "Zufallsgraph, mittlerer Grad 4", "grad10": "Zufallsgraph, mittlerer Grad 10", "dicht": "dicht (jede Kante mit 1/2)",
            "regulaer4": "4-regulär zufällig", "torus10": "Torus 10 × 10", "torus9x11": "Torus 9 × 11", "dreieck": "Dreiecksgitter 10 × 10"}
LARGE_N = 100                                                  # Torus 9 x 11 hat 99 Knoten
ORDERS = {"zufall": "Zufallsfolge", "grad": "Grad absteigend", "breite": "Breitensuche", "adaptiv": "adaptiv"}
TIES = {"null": "Seite 0", "zufall": "Zufall", "kleiner": "kleinere Seite"}
THROWS = (1, 10, 100, 1000, 10000)                             # 10 000 x m Kantenvergleiche; dicht: m etwa 2 475
N_RANDOM_ORDERS = 100                                          # Zufallsfolgen je Instanz
N_LS_STARTS = 20
TABU_FACTOR = 20                                               # Tabu: 20 n Züge, je Zug werden alle n Knoten geprüft
SPREAD_LIMIT = 4                                               # Setzung: bis zu so vielen Prozentpunkten Abstand heißt es „höchstens … auseinander“

# --------------------------------------------------------------------------- kleiner Stichprobenraum
NETS = {"grad4": "Zufallsgraph, mittlerer Grad 4 (100 Knoten)", "grad10": "Zufallsgraph, mittlerer Grad 10 (100 Knoten)",
        "pfad63": "Pfad mit 63 Knoten", "gitter8": "Gitter 8 × 8", "torus10": "Torus 10 × 10"}
STRUCTURED_NETS = ("pfad63", "gitter8", "torus10")             # nur hier hat die Nummerierung „der Reihe nach“ eine Struktur
NUMBERINGS = {"reihe": "der Reihe nach (zeilenweise bzw. entlang)", "zufall": "gemischt (Zufalls-Seed)"}
N_COMPARE_NUMBERINGS = 100
COMPARE_SEED = 4711                                            # fester Strom für die Vergleichsnummerierungen, unabhängig vom Zufalls-Seed
N_FREE_REPEATS = 50

# --------------------------------------------------------------------------- Erst ziehen, dann löschen
DELETE_GRAPHS = {"grad3": "Zufallsgraph, mittlerer Grad 3", "grad6": "Zufallsgraph, mittlerer Grad 6",
                 "grad12": "Zufallsgraph, mittlerer Grad 12", "regulaer3": "3-regulär zufällig",
                 "geometrisch": "geometrisch (Punkte im Quadrat)", "schief": "schiefe Grade (vorzugsweises Anhängen)",
                 "kette": "Blockkette (Falle), 198 Knoten"}
DELETE_SIZES = (60, 200)
DELETE_ORDERS = {"zufall": "Zufallsfolge", "grad": "einmal nach Grad sortiert", "nummern": "Nummernfolge (Blockkette: blockweise)",
                 "mindest": "kleinster Restgrad zuerst"}
DELETE_TIE_LABELS = {"streng": "streng (verwerfen)", "nehmen": "nehmen, wenn kein Nachbar gewählt ist"}
EPS_CHOICES = ("0", "0.5", "1", "2", "5")                      # Anteil gestrichener Kanten der Blockkette in Prozent
CHAIN_BLOCK, CHAIN_LINKS = 6, 16                               # 33 Blöcke, 198 Knoten, 1 407 Kanten
CHAIN_OPTIMUM = 96
TRAP_LOW = 20                                                  # Setzungen: Prozent von 96 bzw. Knotenzahlen für die Fallen-Zeile
TRAP_GREEDY_FREE = 77
TRAP_GREEDY_STUCK = 20
N_DRAWS = 1000                                                 # 1 000 Züge je Graph, n <= 200

# --------------------------------------------------------------------------- Zufall
SEED_MAX, DEFAULT_SEED = 999999, 1
# Marken der Zufallsströme (je Zweck ein eigener Strom, aus Zufalls-Seed und Marke gemischt)
TAG_SMALL_GRAPH, TAG_SMALL_ORDER, TAG_SMALL_TIE = 11, 12, 13
TAG_LARGE_GRAPH, TAG_LARGE_LABELS = 21, 22
TAG_ORDERS, TAG_ORDER_TIES, TAG_DEGREE, TAG_BFS, TAG_ADAPTIVE, TAG_ADAPTIVE_TIE, TAG_SINGLE_TIE = 31, 32, 33, 34, 35, 36, 37
TAG_LS, TAG_TABU, TAG_THROWS = 41, 42, 43
TAG_NET_GRAPH, TAG_NET_NUMBERING, TAG_NET_FREE, TAG_NET_ADAPTIVE = 51, 52, 53, 54
TAG_DEL_GRAPH, TAG_DEL_LABELS, TAG_DEL_STRIKE, TAG_DEL_ORDER, TAG_DEL_RANK, TAG_DEL_RANDOM_GREEDY, TAG_DEL_DRAWS = 61, 62, 63, 64, 65, 66, 67

# --------------------------------------------------------------------------- Standardwerte der Einstellungen (zugleich erstes Preset)
DEFAULTS = {"g_graph": "pfad4", "g_n": SMALL_N_DEFAULT, "g_dichte": DENSITY_DEFAULT, "g_folge": "ungeschickt", "g_tie": "null",
            "family": "grad4", "order": "zufall", "tie": "null", "k": 100, "net": "grad4", "numbering": "reihe",
            "dgraph": "grad6", "dsize": 60, "dorder": "zufall", "dtie": "streng", "deps": "0", "dfill": False,
            "seed_input": DEFAULT_SEED}

# --------------------------------------------------------------------------- Farben
COLOR_SIDE0 = "#2F6B65"
COLOR_SIDE1 = "#E3A33B"
COLOR_OPEN = "#c9c9c9"
COLOR_CUT = "#d1495b"
COLOR_LINE = "#4c78a8"
COLOR_GREY = "rgba(150,150,150,0.55)"
COLOR_MARK = "#7b4fa8"

LEITFRAGEN = ("Wie kommt man an das heran, was der Zufall zusagt, und wie weit reicht die Zusage? "
              "Und was legt die Zusage nicht fest?")

# --------------------------------------------------------------------------- Presets (alle mit Zufalls-Seed 1; „gewählt“ = nach dem Ergebnis ausgesucht)
PRESETS = {
    "Pfad: ungeschickte Folge": {},
    "Würfel": {"g_graph": "wuerfel", "g_folge": "ungeschickt"},
    "Fünfeck: jede Folge gleich": {"g_graph": "fuenfeck", "g_folge": "zufall"},
    "Zufallsgraph, Grad 4": {"family": "grad4", "order": "adaptiv", "k": 1000},
    "Torus 10×10": {"family": "torus10", "order": "adaptiv"},
    "Dicht: wenig zu holen": {"family": "dicht", "order": "adaptiv"},
    "Pfad: Nummern passen": {"net": "pfad63", "numbering": "reihe"},
    "Blockkette (Falle)": {"dgraph": "kette", "dorder": "zufall"},
}
PRESET_HELP = {
    "Pfad: ungeschickte Folge": "Treppe: Pfad a-b-c-d in der Folge a, d, b, c, Gleichstand „Seite 0“. Nach dem Ergebnis ausgesucht.",
    "Würfel": "Treppe: Würfel in einer schlechtesten Reihenfolge.",
    "Fünfeck: jede Folge gleich": "Treppe: Fünfeck, Zufallsfolge.",
    "Zufallsgraph, Grad 4": "Experimente 1 und 2: Zufallsgraph mit mittlerem Grad 4, adaptive Folge, 1 000 Würfe.",
    "Torus 10×10": "Experimente 1 und 2: Torus 10 × 10 mit zufälliger Nummerierung, adaptive Folge. Nach dem Ergebnis ausgesucht.",
    "Dicht: wenig zu holen": "Experimente 1 und 2: dichter Zufallsgraph, adaptive Folge.",
    "Pfad: Nummern passen": "Reiter „Kleiner Stichprobenraum“: Pfad mit 63 Knoten, der Reihe nach nummeriert. Nach dem Ergebnis ausgesucht.",
    "Blockkette (Falle)": "Reiter „Erst ziehen, dann löschen“: Blockkette ohne gestrichene Kanten, Zufallsfolge. Nach dem Ergebnis ausgesucht.",
}

# Aus dem Erwartungswert wird ein Verfahren (Streamlit-Demo)

**[→ Demo live ausprobieren](https://sebastianhanisch-erwartungswert-verfahren-demo.streamlit.app/)**

Konzept-Demo der Reihe „Probabilistische Methode“ (Themenfeld „Zufall als Verfahren“) für das Portfolio von [Sebastian Hanisch](https://sebastianhanisch.net). Alle Graphen sind ausgedacht: Zufallsgraphen, Gitter und gebaute Beispiele. Es gibt bewusst keine Logistik-Kulisse.

Beim **größten Schnitt** bekommt jeder Knoten eines Graphen eine von zwei Seiten; gezählt werden die Kanten zwischen verschiedenen Seiten. Würfelt man jede Seite unabhängig, ist der Erwartungswert m/2 (m = Zahl der Kanten). Die Seite macht daraus durch **schrittweises Festlegen (derandomisieren)** mit bedingten Erwartungswerten ein Verfahren und fragt, was die Zusage dabei offenlässt. Zwei Reiter zeigen Nebengegenstände: einen **kleinen Stichprobenraum** und die Löschmethode **„Erst ziehen, dann löschen“** für unabhängige Mengen.

**Einordnung.** Die Seite ist die Wurzel der Reihe. Die Seite „Ein Weg je Auftrag“ setzt an, wo viele Grenzen zugleich gelten sollen und die schrittweise gehaltene Summe nicht mehr selbst das Ziel ist. Zur Seite „Gleicher Erwartungswert, anderes Verhalten“ ist sie ein Kontrast: Dort ist die Reihenfolge selbst der Zufall, und zugesagt ist ein Mittelwert.

## Warum dieses Problem

> Wie kommt man an das heran, was der Zufall zusagt, und wie weit reicht die Zusage? Und was legt die Zusage nicht fest?

**Kernbotschaft.** Wer die Knoten nacheinander so festlegt, dass der bedingte Erwartungswert nicht fällt, bekommt beim größten Schnitt in jeder Reihenfolge und mit jeder Gleichstandsregel mindestens m/2. Wie viel darüber herauskommt, legt der Beweis nicht fest: Auf 20 Zufallsgraphen mit 100 Knoten und mittlerem Grad 4 schneidet eine Zufallsfolge mit „Seite 0“ bei Gleichstand im Mittel 75,3 % der Kanten, die adaptive Reihenfolge 81,4 %. Beim zweiten Objekt, der Löschmethode, liegt die derandomisierte Fassung in Zufallsfolge auf sechs Zufallsfamilien hinter der Mindestgrad-Gier; in der Folge „kleinster Restgrad zuerst“ ist sie dieselbe Gier mit einer zusätzlichen Schwelle, die auf den meisten dieser Graphen nie greift.

**Kontrolle.** Ein Lauf Tabu-Suche mit 2 000 Zügen schneidet auf den Grad-4-Graphen im Mittel 83,9 %. Das ist ein Mehrfaches an Rechenarbeit: rund 15-mal so viele gelesene Nachbarschaftseinträge wie ein Durchgang (Grad 10: 19-mal, dicht: 21-mal), und in jedem Zug werden zusätzlich alle Knoten geprüft. Schon 100 Züge (rund 2 Durchgänge an Einträgen) liegen auf diesen drei Familien im Mittel vor der adaptiven Reihenfolge.

## Vorab: ein Befund, der ein Satz ist

Es gelten die Zahlen, die sich aus diesem Repo nachrechnen lassen (Tabellen unten). Ein Punkt ist dabei nicht nur ein Messbefund, sondern ein Satz:

* **Bei der adaptiven Folge ändert die Seitenregel an der Zahl der geschnittenen Kanten nichts, solange die Knotenwahl gleich bleibt.** Gemessen ist die Differenz auf jeder Instanz exakt 0 (Beweis auch in 📐): Einen Gleichstand c₀ = c₁ gibt es bei der adaptiven Folge nur, wenn alle offenen Knoten ausgeglichen sind. Die andere Seite zu wählen spiegelt dann die folgenden Seiten bis zum nächsten Gleichstand und ändert keinen Betrag |c₀ − c₁|; dort gilt dasselbe Argument erneut. Die Größe des Schnitts bleibt also gleich, die Aufteilung selbst nicht unbedingt.

## Modell

* **Graph:** ungerichtet, ohne Gewichte, ohne Schleifen und Mehrfachkanten. Die Zusage m/2 gilt auch mit nichtnegativen Gewichten; die gemessenen Anteile nicht.
* **Wurf:** jede Seite unabhängig mit 1/2, E[Schnitt] = m/2, Varianz m/4.
* **Bedingte Erwartung:** E[Schnitt | Festlegungen] = geschnittene Kanten zwischen festgelegten Knoten + (Kanten mit mindestens einem offenen Ende)/2. Hat der nächste Knoten c₀ bzw. c₁ gesetzte Nachbarn auf Seite 0 bzw. 1, kommt er auf die Seite mit weniger Nachbarn; die Stufe ist |c₀ − c₁|/2 ≥ 0. Daraus: Schnitt = m/2 + ½ Σ |c₀ − c₁|.
* **Reihenfolgen:** Nummern, Zufall, Grad absteigend (Gleichstand Zufall), Breitensuche (zufälliger Start, Nachbarn gemischt), **adaptiv** (als Nächstes ein offener Knoten mit größtem |c₀ − c₁|, Gleichstand der Knotenwahl Zufall).
* **Gleichstand der Seite:** „Seite 0“, „Zufall“ oder „kleinere Seite“. Die Zahlen gelten, wenn nichts anderes steht, für „Seite 0“.
* **Aufwand:** gelesene Einträge der Nachbarschaftslisten. Ein Lauf des Verfahrens = 2m Einträge = 1 Durchgang. Nicht mitgezählt sind das Bilden der Reihenfolge und die Wahl des nächsten Knotens bzw. Zugs.
* **Löschmethode** (nur für m ≥ n/2): Jeder Knoten kommt mit p = n/(2m) in S; zugesagt ist E[|S| − |E(S)|] = n²/(4m). Derandomisiert: Werte q_v (p offen, 1 genommen, 0 verworfen), Schätzer Σ q_v − Σ_Kanten q_u q_v. Ein Knoten wird genommen, wenn die Nachbarsumme unter 1 liegt, verworfen, wenn sie darüber liegt. Bei genau 1 sind beide Wahlen erlaubt: „streng“ verwirft, „nehmen“ nimmt, wenn kein Nachbar gewählt ist. Alle Entscheidungen sind ganzzahlig gerechnet.

## Methodik

* **Verfahren:** das Gierverfahren SG (jeder Knoten auf die Seite mit weniger gesetzten Nachbarn) in verschiedenen Reihenfolgen. Die adaptive Reihenfolge entspricht der **Auswahlregel von SG3** (Start und Gleichstände weichen ab).
* **Vergleich:** Würfe (k bis 10 000), Lokalsuche (immer der beste Seitenwechsel, Gleichstand Zufall; ein Start und der beste von 20), Tabu-Suche mit 20n Zügen (Sperrdauer n // 10 + 0 bis 9 Züge, Ausnahme für neue Bestwerte), dazu eingefroren Tabu mit 100 und 200 Zügen und „adaptiv + Nachbessern“.
* **Kleiner Stichprobenraum:** Seite des Knotens mit Nummer v = Parität von r AND (v+1), r = 0 … 2^b − 1, b = Bitlänge von n.
* **Löschmethode:** Zufallsfolge, einmal nach Grad sortiert, Nummernfolge, „kleinster Restgrad zuerst“ (Nachbarn eines Genommenen sofort verwerfen); Messlatte Mindestgrad-Gier mit denselben Vorrangzahlen bei Gleichstand; Kontrollen mit Auffüllen, Zufallsgier und Gier in sortierter Gradfolge.
* **Zufall:** SplitMix64 (`ewv_rng.py`, Kopie der Vorlage, dazu ein bitgleicher numpy-Baustein); je Zweck ein eigener Strom. Kein Löser. Die Verfahren entscheiden ganzzahlig; Gleitkommazahlen kommen nur beim Ziehen vor (53-Bit-Zufallszahl gegen eine Wahrscheinlichkeit, geometrische Graphen über quadrierte Abstände), mit den nach IEEE 754 exakt gerundeten Grundrechenarten.
* **Eingefroren:** alle Messreihen in `ewv_messungen.json`, erzeugt von `tools/ewv_make_messungen.py` (`--check` rechnet neu und vergleicht). Instanzen der großen Graphen und der Löschfamilien haben die Zufalls-Seeds ab 1001 und lassen sich in der App ansehen.

## Befunde (gemessen, keine Behauptungen)

Jede Tabellenzeile wird wörtlich aus `ewv_messungen.json` erzeugt (`tests/readme_rows.py`) und in `tests/test_claims.py` verlangt; ein Teil der Messreihen wird dort neu gerechnet.

### Handwerte

| Frage | Befund | Test |
|---|---|---|
| Pfad a-b-c-d, ein Wurf | 0, 1, 2, 3 Kanten mit 1/8, 3/8, 3/8, 1/8; Erwartung 3/2, Varianz 3/4 | `test_ein_wurf_auf_dem_pfad` |
| Pfad, Folge a, d, b, c | Treppe 3/2, 3/2, 3/2, 2, 2; von 24 Folgen liefern 6 nur 2 und 18 drei Kanten | `test_treppe_auf_dem_pfad_von_hand`, `test_alle_24_reihenfolgen_des_pfads` |
| Würfel (8 Knoten) | von 40 320 Folgen liefern 30 240 alle 12 Kanten, 7 200 neun, 2 880 acht | `test_wuerfel_40320_reihenfolgen` |
| Fünfeck, vollständige Graphen bis 7 Knoten | jede Folge dasselbe Ergebnis | `test_fuenfeck_jede_reihenfolge_vier`, `test_vollstaendiger_graph_jede_folge_groesster_schnitt` |
| Pfad mit 7 Knoten, Nummern der Reihe nach | die 8 Punkte schneiden 0, 6, 3, 3, 1, 5, 2, 4; Mittel 3 = m/2, Varianz 7/2 statt 3/2 | `test_raum_auf_dem_pfad_mit_7_knoten` |
| Torus 9 × 11 | größter Schnitt 178 von 198 (20 ungerade Ringe, Schachbrett) | `test_torus_9x11_ringschranke` |
| K3-I3-K3-I3-K3, Zufallsfolge exakt | „streng“ Mittel 3,38 (6 in 5,0 %), „nehmen“ Mittel 4,23 (6 in 24,9 %) | `test_k3_kette_exakte_verteilung_und_stichprobe` |
| K3-I3-K3-I3-K3, ein Zug (alle 2^15 Ziehungen) | mit Wahrscheinlichkeit 59,8 % liegt die Beweisgröße unter n²/(4m), mit 39,8 % die Menge nach dem Löschen (meiste Konflikte zuerst) | `test_k3_kette_ein_zug_exakt_ueber_alle_ziehungen` |

### Sätze (mit Voraussetzung)

| Aussage | Geprüft |
|---|---|
| In **jeder** Reihenfolge und mit **jeder** Gleichstandsregel mindestens m/2, auch mit nichtnegativen Gewichten | alle Graphen bis 5 Knoten, Zufallsgraphen, gewichtet mit eigenem Code (`test_jede_reihenfolge_erreicht_die_haelfte_auf_allen_graphen_bis_5_knoten_mit_jeder_gleichstandswahl`, `test_mit_nichtnegativen_gewichten_haelt_jede_folge_die_haelfte`) |
| Zusammenhängender, zweiteilbarer Graph und zusammenhängende Folge (jeder Knoten nach dem ersten hat einen gesetzten Nachbarn): **alle** Kanten. Gilt für Breitensuche, Tiefensuche und adaptiv. Ohne die Bedingung nicht (a, d, b, c) | alle 27 solchen Graphen bis 6 Knoten (`test_zusammenhaengende_folge_auf_zweiteilbarem_graphen_schneidet_alles_auch_mit_tiefensuche`) |
| Zu jedem Graphen gibt es eine Reihenfolge, mit der das Verfahren **mit „Seite 0“** einen größten Schnitt liefert (der Beweis setzt diesen Schnitt voraus; eine solche Reihenfolge allgemein zu finden ist NP-schwer). Auch mit nichtnegativen Gewichten | alle Graphen bis 6 Knoten, 60 Zufallsgraphen bis 10 Knoten, 200 gewichtete (`test_groesster_schnitt_ueber_eine_reihenfolge_mit_seite_0`, `test_mit_nichtnegativen_gewichten_gibt_es_eine_folge_mit_groesstem_schnitt`) |
| **Adaptiv:** Bei fester Knotenfolge hängt die Zahl der geschnittenen Kanten nicht an der Seitenwahl bei c₀ = c₁ | alle Graphen bis 5 Knoten mit jeder Knoten- und Seitenwahl (`test_adaptiv_schnitt_haengt_bei_fester_knotenfolge_nie_an_der_seitenwahl`); auf den 140 Instanzen Differenz exakt 0 (`test_adaptiv_seitenregel_in_der_messung_exakt_null`) |
| Mittel über den kleinen Raum genau m/2; Varianz ¼ Σ c_d², nie unter m/4 | 60 Zufallsgraphen gegen eigene Schleife (`test_raum_gegen_bitweise_schleife_und_varianzformel`) |
| Derandomisierte Löschmethode löscht nie, Schätzer fällt nie, Ende ≥ n²/(4m); „bei Gleichstand immer nehmen“ wäre falsch (eine Kante, p = 1) | ganzzahlig gegen Bruchrechnung (`test_loeschen_ganzzahlig_gegen_brueche_und_loescht_nie`, `test_gegenbeispiel_bei_gleichstand_immer_nehmen`) |
| Die Mindestgrad-Gier erreicht die Schranke von Caro und Wei, und diese ist bei m ≥ n/2 mindestens n²/(4m) | Zufallsgraphen (`test_mindestgrad_gier_erreicht_caro_wei`, `test_caro_wei_ist_unter_der_voraussetzung_mindestens_n_quadrat_durch_4m`) |

### Ein Wurf gegen ein Verfahren

Sieben Familien (Grad 3, Grad 10, dicht, 3-regulär, Torus, Dreiecksgitter, geometrisch), je 30 Instanzen je Größe (bei Torus und Dreiecksgitter derselbe Graph, neu nummeriert), 10 000 Würfe je Instanz, Verfahren in einer Zufallsfolge mit „Seite 0“.

| n | Instanzen | Würfe mit mindestens m/2 (Mittel) | Varianz eines Wurfs / (m/4) | bester von 100 / 1 000 / 10 000 Würfen erreicht das Verfahren (Instanzen) |
|---|---|---|---|---|
| ≈ 20 | 210 | 57,2 % | 1,000 | 45 / 120 / 180 |
| ≈ 60 | 210 | 54,1 % | 0,999 | 0 / 0 / 1 |
| ≈ 200 | 210 | 52,5 % | 0,999 | 0 / 0 / 0 |

### Welche Reihenfolge?

Anteil geschnittener Kanten in %, Mittel über 20 Instanzen je Familie, n = 100 (Torus 9 × 11: 99), „Seite 0“. Feste Netze in 20 zufälligen Nummerierungen. Zufallsfolge = Mittel von 200 Folgen; „beste v. 20/200“ = beste dieser Folgen; Grad, Breitensuche, adaptiv je Mittel über 20 Läufe; Lokalsuche Mittel bzw. Bestes von 20 Starts; Tabu 20n Züge, ein Lauf.

| Familie | Zufallsfolge | beste v. 20 | beste v. 200 | Grad | Breitensuche | adaptiv | Lokalsuche 1 | Lokalsuche beste v. 20 | Tabu 1 Lauf |
|---|---|---|---|---|---|---|---|---|---|
| Grad 4 | 75,3 | 79,1 | 80,5 | 76,9 | 77,7 | 81,4 | 77,5 | 81,0 | 83,9 |
| Grad 10 | 66,2 | 68,5 | 69,7 | 66,7 | 66,7 | 70,4 | 68,5 | 70,8 | 72,2 |
| dicht | 55,6 | 56,5 | 56,9 | 55,6 | 55,5 | 57,1 | 56,7 | 57,5 | 57,8 |
| 4-regulär | 76,3 | 79,9 | 81,7 | 76,2 | 78,3 | 81,7 | 74,9 | 79,0 | 85,1 |
| Torus 10 × 10 | 81,7 | 88,9 | 94,2 | 81,9 | 100,0 | 100,0 | 81,1 | 89,5 | 100,0 |
| Torus 9 × 11 | 81,7 | 87,8 | 89,5 | 81,5 | 89,8 | 89,9 | 81,2 | 88,0 | 89,9 |
| Dreiecksgitter | 65,4 | 66,8 | 67,2 | 66,0 | 66,5 | 66,9 | 64,7 | 66,2 | 68,1 |

Zählungen je Instanz (vorn/gleich/hinten aus Sicht der adaptiven Folge, je Mittel ihrer 20 Läufe; Differenz in Punkten ± Standardfehler):

| Familie | gegen Zufallsfolge | gegen Lokalsuche 1 Start | gegen Lokalsuche beste v. 20 | gegen beste v. 200 Folgen | gegen Tabu |
|---|---|---|---|---|---|
| Grad 4 | 20/0/0 | 20/0/0 | +0,49 ± 0,26 (14/0/6) | +0,97 ± 0,22 (14/0/6) | 0/0/20 |
| Grad 10 | 20/0/0 | 20/0/0 | -0,42 ± 0,14 (3/0/17) | +0,72 ± 0,13 (18/0/2) | 0/0/20 |
| dicht | 20/0/0 | 20/0/0 | -0,33 ± 0,03 (0/0/20) | +0,29 ± 0,03 (20/0/0) | 0/0/20 |
| 4-regulär | 20/0/0 | 20/0/0 | +2,63 ± 0,28 (20/0/0) | +0,03 ± 0,19 (10/2/8) | 0/0/20 |
| Torus 10 × 10 | 20/0/0 | 20/0/0 | +10,55 ± 0,64 (20/0/0) | +5,75 ± 0,60 (19/1/0) | 0/20/0 |
| Torus 9 × 11 | 20/0/0 | 20/0/0 | +1,87 ± 0,30 (17/3/0) | +0,35 ± 0,13 (6/14/0) | 0/20/0 |
| Dreiecksgitter | 20/0/0 | 20/0/0 | +0,65 ± 0,08 (20/0/0) | -0,29 ± 0,04 (0/0/20) | 0/0/20 |

Zusammen: Die adaptive Folge liegt in 140 von 140 Instanzen vor der Zufallsfolge (Mittel) und vor einem Lauf der Lokalsuche im Mittel. Gegen den einen Tabu-Lauf ist sie in keiner Instanz vorn, in 40 gleich (beide Tori), in 100 dahinter. Gegen den besten von 20 Neustarts der Lokalsuche liegt sie auf „dicht“ (20 von 20) und Grad 10 (17 von 20) dahinter; auf Grad 4 ist der Unterschied im Mittel nicht trennbar (höchstens 2 Standardfehler). Gegen die beste von 200 Zufallsfolgen ist sie auf 4-regulär nicht trennbar, auf dem Dreiecksgitter liegen die 200 Folgen in 20 von 20 Instanzen vorn. Beides gilt für die zufällige Wahl unter gleich großen |c₀ − c₁|; eine andere Regel der Knotenwahl kann das ändern (siehe „Gleichstandsregeln“). Auf „dicht“ liegen die acht Spalten ohne „beste v. 200“ innerhalb von 2,4 Punkten. Die Tabu-Suche liegt in allen 7 Familienmitteln vor der besten von 20 Zufallsfolgen. Nach gelesenen Einträgen ist das ähnlich viel (20 Folgen sind 20 Durchgänge, der Tabu-Lauf liest je Familie im Mittel 15 bis 21 Durchgänge); die Tabu-Suche prüft aber zusätzlich in jedem Zug alle Knoten (bei n = 100 sind das 200 000 Prüfungen).

Aufwand und Nachbessern (dieselben 20 Instanzen; adaptiv und Tabu hier je Instanz Mittel über 20 Läufe; in Klammern Wechsel bzw. Durchgänge an Einträgen; in jedem Tabu-Zug werden zusätzlich alle Knoten geprüft):

| Familie | adaptiv | adaptiv + Nachbessern (Wechsel) | Tabu 100 Züge (Durchgänge) | Tabu 200 | Tabu 2 000 (Durchgänge) | Tabu 100 − adaptiv (vorn/gleich/hinten) | Tabu 200 gegen Nachbessern |
|---|---|---|---|---|---|---|---|
| Grad 4 | 81,32 | 81,71 (0,7) | 82,17 (1,8) | 82,93 | 83,87 (15,2) | +0,86 ± 0,11 (18/0/2) | 20/0/0 |
| Grad 10 | 70,38 | 70,77 (1,4) | 71,30 (1,9) | 71,79 | 72,22 (19,2) | +0,91 ± 0,06 (20/0/0) | 20/0/0 |
| dicht | 57,12 | 57,29 (2,2) | 57,58 (2,0) | 57,74 | 57,85 (21,0) | +0,46 ± 0,03 (20/0/0) | 20/0/0 |

### Gleichstandsregeln

Zufallsfolge, dieselben 100 Folgen je Instanz für alle drei Seitenregeln, Lokalsuche 100 Starts, 20 Instanzen, gepaart, in % bzw. Punkten.

| Familie | Seite 0 | Zufall | kleinere Seite | Lokalsuche | Seite 0 − Zufall | Seite 0 − Lokalsuche | Zufall − Lokalsuche |
|---|---|---|---|---|---|---|---|
| Grad 4 | 75,39 | 73,93 | 73,79 | 77,40 | +1,47 ± 0,07 | -2,01 ± 0,10 | -3,48 ± 0,09 |
| Grad 10 | 66,19 | 65,76 | 65,63 | 68,44 | +0,43 ± 0,04 | -2,25 ± 0,06 | -2,68 ± 0,05 |
| dicht | 55,61 | 55,55 | 55,46 | 56,74 | +0,05 ± 0,01 | -1,13 ± 0,02 | -1,19 ± 0,02 |
| 4-regulär | 76,27 | 74,74 | 74,46 | 75,12 | +1,52 ± 0,06 | +1,15 ± 0,07 | -0,37 ± 0,06 |
| Torus 10 × 10 | 81,70 | 78,89 | 78,61 | 81,23 | +2,81 ± 0,09 | +0,46 ± 0,11 | -2,35 ± 0,14 |
| Torus 9 × 11 | 81,59 | 78,85 | 78,57 | 81,20 | +2,73 ± 0,12 | +0,39 ± 0,15 | -2,35 ± 0,11 |
| Dreiecksgitter | 65,47 | 64,97 | 64,91 | 64,65 | +0,50 ± 0,02 | +0,81 ± 0,02 | +0,32 ± 0,03 |

„Seite 0“ liegt in allen 7 Familienmitteln über „Zufall“; „kleinere Seite“ liegt in keinem Familienmittel über „Zufall“. Auf drei Familien (4-regulär, beide Tori) dreht die Regel das Vorzeichen von „Zufallsfolge gegen Lokalsuche“. **Für eine einzelne Folge gilt der Vorsprung nicht:** Auf dem Pfad in der Folge a, d, b, c liefert „Seite 0“ sicher 2, „Zufall“ im Mittel 5/2 (`test_seite_0_kostet_auf_a_d_b_c_sicher_eine_kante_zufall_im_mittel_nicht`). Warum „Seite 0“ im Mittel hilft, ist nicht gemessen.

Knotenwahl bzw. Reihenfolge bei Gleichstand: Zufall (Mittel über 20 Läufe) gegen kleinste Nummer (ein Lauf je Instanz, zufällige Nummerierung):

| Familie | adaptiv: Zufall / Nummer | Breitensuche: Zufall / Nummer | Grad: Zufall / Nummer |
|---|---|---|---|
| Grad 4 | 81,45 / 81,17 | 77,73 / 76,98 | 76,95 / 76,56 |
| Grad 10 | 70,39 / 70,30 | 66,69 / 67,49 | 66,73 / 66,19 |
| dicht | 57,15 / 57,16 | 55,51 / 55,44 | 55,60 / 55,55 |
| 4-regulär | 81,68 / 81,90 | 78,27 / 78,70 | 76,23 / 75,35 |
| Torus 10 × 10 | 100,00 / 100,00 | 100,00 / 100,00 | 81,94 / 81,20 |
| Torus 9 × 11 | 89,90 / 89,90 | 89,84 / 89,90 | 81,45 / 80,56 |
| Dreiecksgitter | 66,89 / 66,88 | 66,48 / 66,42 | 65,95 / 66,07 |

Beim Wechsel von Zufall auf kleinste Nummer ändert sich das Familienmittel der adaptiven Folge um höchstens 0,28 Punkte, Breitensuche und Grad um höchstens 0,90. Andere Regeln sind damit nicht abgedeckt. Wählt die adaptive Folge unter gleich großen |c₀ − c₁| zuerst den Knoten mit den meisten gesetzten Nachbarn (dann Zufall), liegt ihr Familienmittel auf dem Dreiecksgitter um 1,02 Punkte höher (4-regulär: 0,83), und sie liegt auf dem Dreiecksgitter in 20 von 20 Instanzen vor der besten von 200 Zufallsfolgen. Diese Regel ist nicht in der App; die Zahlen rechnet `tests/test_claims.py` neu.

### Verdikt „höchstens 4 Punkte auseinander“

Die Grenze von 4 Punkten ist eine Setzung. Spanne der sieben in der App beschrifteten Werte (ohne die grauen Einzelfolgen) je Instanz, 60 Instanzen je Familie (Zufalls-Seeds 2001 bis 2060), adaptive Folge:

| Familie | Spanne (kleinste bis größte, Punkte) | höchstens 4 |
|---|---|---|
| Grad 4 | 7,1 bis 11,8 | 0 von 60 |
| Grad 10 | 5,3 bis 7,9 | 0 von 60 |
| dicht | 2,0 bis 3,4 | 60 von 60 |
| 4-regulär | 8,3 bis 13,0 | 0 von 60 |
| Torus 10 × 10 | 18,3 bis 26,0 | 0 von 60 |
| Torus 9 × 11 | 8,1 bis 14,1 | 0 von 60 |
| Dreiecksgitter | 2,5 bis 4,2 | 57 von 60 |

### Kleiner Stichprobenraum

Zufallsgraphen, 20 je Zelle: bester Punkt des Raums (Mittel über 100 gemischte Nummerierungen), bester von ebenso vielen freien Würfen (Mittel über 50 Wiederholungen), derandomisiert in Zufallsfolge (Mittel über 50 Folgen; Aufwand ein Durchgang statt 2^b Auswertungen). Anteile in %.

| n | Grad | 2^b | Raum | freie Würfe | derandomisiert | Raum − freie Würfe (Punkte) | derandomisiert vor dem Raum |
|---|---|---|---|---|---|---|---|
| 20 | 4 | 32 | 67,0 | 65,7 | 74,4 | +1,30 ± 0,12 (19 von 20 vorn) | 20 von 20 |
| 20 | 10 | 32 | 59,3 | 58,6 | 62,8 | +0,65 ± 0,05 (20 von 20 vorn) | 20 von 20 |
| 60 | 4 | 64 | 61,1 | 60,6 | 75,2 | +0,52 ± 0,07 (19 von 20 vorn) | 20 von 20 |
| 60 | 10 | 64 | 57,0 | 56,6 | 65,7 | +0,44 ± 0,04 (20 von 20 vorn) | 20 von 20 |
| 100 | 4 | 128 | 59,4 | 59,1 | 75,4 | +0,26 ± 0,04 (19 von 20 vorn) | 20 von 20 |
| 100 | 10 | 128 | 56,0 | 55,7 | 66,1 | +0,33 ± 0,04 (20 von 20 vorn) | 20 von 20 |
| 200 | 4 | 256 | 57,2 | 57,0 | 75,2 | +0,19 ± 0,04 (16 von 20 vorn) | 20 von 20 |
| 200 | 10 | 256 | 54,6 | 54,5 | 66,4 | +0,13 ± 0,03 (16 von 20 vorn) | 20 von 20 |

**Die Falle: Nummern, die zur Struktur passen.** Natürliche Nummerierung (entlang bzw. zeilenweise, bester Punkt) gegen 100 gemischte; dazu freie Würfe (200 Wiederholungen) und das Verfahren in Zufallsfolge (Mittel über 200). Anteile in %.

| Netz | 2^b | der Reihe nach | gemischt: Mittel (größte) | freie Würfe | derandomisiert, Zufallsfolge |
|---|---|---|---|---|---|
| Pfad 63 | 64 | 100,0 | 66,1 (≤ 75,8) | 64,5 | 87,0 |
| Pfad 100 | 128 | 100,0 | 63,6 (≤ 71,7) | 62,9 | 86,5 |
| Gitter 8 × 8 | 128 | 92,9 | 62,4 (≤ 70,5) | 62,7 | 83,9 |
| Gitter 10 × 10 | 128 | 81,1 | 60,1 (≤ 65,6) | 59,7 | 83,6 |
| Torus 8 × 8 | 128 | 87,5 | 62,0 (≤ 68,8) | 61,8 | 81,6 |
| Torus 10 × 10 | 128 | 80,0 | 59,4 (≤ 63,0) | 59,2 | 81,6 |
| Würfel Q6 | 128 | 84,4 | 59,8 (≤ 63,5) | 59,5 | 80,3 |
| K₃₂,₃₂ | 128 | 96,9 | 55,5 (≤ 60,9) | 55,9 | 100,0 |

Auf allen 8 Netzen liegt die natürliche Nummerierung über der besten der 100 gemischten. Auf dem fortlaufend nummerierten Pfad schneidet r = 1 jede Kante. Mit gemischten Nummern bleibt im Mittel etwa so viel wie bei freien Würfen (Pfad 63: 66,1 gegen 64,5 %). Auch zeilenweise nummeriert ist der Raum nicht durchweg besser als das Verfahren in Zufallsfolge (Torus 10 × 10: 80,0 gegen 81,6 %). Die Werte „der Reihe nach“ hängen an dieser Nummerierung: In Schlangenlinie nummeriert (jede zweite Zeile rückwärts) schneidet auf dem Torus 10 × 10 ein Punkt alle 200 Kanten.

### Erst ziehen, dann löschen

Sechs Familien, n = 60 und 200, je 30 Graphen (Zufalls-Seeds 1001 bis 1030). Mittlere Mengengrößen:

| Familie | Zusage n²/(4m) | derandomisiert, Zufallsfolge | Mindestgrad-Gier | Zufallsgier |
|---|---|---|---|---|
| Grad 3, n = 60 | 10,0 | 28,3 | 31,1 | 26,9 |
| Grad 6, n = 60 | 5,1 | 20,3 | 22,7 | 18,9 |
| Grad 12, n = 60 | 2,5 | 12,9 | 15,1 | 11,8 |
| 3-regulär, n = 60 | 10,0 | 22,2 | 25,2 | 22,6 |
| geometrisch, n = 60 | 6,1 | 17,6 | 19,7 | 16,7 |
| schiefe Grade, n = 60 | 5,3 | 26,4 | 28,7 | 24,2 |
| Grad 3, n = 200 | 33,1 | 95,2 | 105,4 | 91,5 |
| Grad 6, n = 200 | 16,8 | 68,5 | 77,4 | 63,7 |
| Grad 12, n = 200 | 8,3 | 43,7 | 52,5 | 41,5 |
| 3-regulär, n = 200 | 33,3 | 73,3 | 85,9 | 75,0 |
| geometrisch, n = 200 | 18,5 | 55,1 | 62,6 | 52,1 |
| schiefe Grade, n = 200 | 16,9 | 91,3 | 99,7 | 81,8 |

Abstand der Zellmittel zur Mindestgrad-Gier in Knoten (kleinster bis größter über die 12 Zellen), mit zwei Gleichstandsregeln der Gier:

| Fassung | Zellen vorn (Gier mit Zufall) | Abstand | Zellen vorn (Gier mit kleinster Nummer) | Abstand |
|---|---|---|---|---|
| derandomisiert, Zufallsfolge, streng | 0 von 12 | -12,6 bis -2,1 | 0 von 12 | -12,5 bis -2,1 |
| … mit Auffüllen | 0 von 12 | -9,9 bis -1,9 | 0 von 12 | -9,8 bis -1,8 |
| derandomisiert, Zufallsfolge, „nehmen“ | 0 von 12 | -11,3 bis -2,1 | 0 von 12 | -11,3 bis -2,1 |
| derandomisiert, einmal nach Grad, streng | 0 von 12 | -12,1 bis -0,9 | 0 von 12 | -12,0 bis -0,9 |
| … mit Auffüllen | 0 von 12 | -9,7 bis -0,7 | 0 von 12 | -9,6 bis -0,6 |
| derandomisiert, kleinste Nachbarsumme zuerst, streng | 0 von 12 | -20,1 bis -2,0 | 0 von 12 | -20,0 bis -2,1 |
| … mit Auffüllen | 0 von 12 | -10,6 bis -0,9 | 0 von 12 | -10,5 bis -0,9 |
| Zufallsgier | 0 von 12 | -17,8 bis -2,6 | 0 von 12 | -17,9 bis -2,7 |
| Gier in einmal sortierter Gradfolge | 0 von 12 | -10,8 bis -0,6 | 0 von 12 | -10,8 bis -0,5 |

„Nehmen“ statt „streng“ verschiebt die Zellmittel in Zufallsfolge um -0,13 bis +1,27 Knoten. Dass die Menge nicht maximal ist, erklärt in Zufallsfolge nur einen Teil des Rückstands (Auffüllen bringt je Zellmittel 0,1 bis 2,7 Knoten).

**Folge „kleinster Restgrad zuerst“:** Mit denselben Vorrangzahlen wie die Gier ist die derandomisierte Fassung die Gier selbst, solange die Schwelle (nicht nehmen, wenn Restgrad ≥ 2m/n, bei „nehmen“ > 2m/n) nie greift. Auf 12 × 30 = 360 Graphen:

| Gleichstand der Summe | Vorrang bei gleichem Restgrad | dieselbe Menge | Schwelle greift nie | Zellmittel derandomisiert − Gier (Knoten) |
|---|---|---|---|---|
| streng | Zufallszahlen | 289 von 360 | 289 von 360 | -0,20 bis +0,30 |
| streng | kleinste Nummer | 288 von 360 | 288 von 360 | -0,20 bis ±0,00 |
| nehmen | Zufallszahlen | 349 von 360 | 349 von 360 | -0,17 bis ±0,00 |
| nehmen | kleinste Nummer | 348 von 360 | 348 von 360 | -0,10 bis ±0,00 |

Abweichungen mit „streng“ und Zufallszahlen: alle 60 3-regulären Graphen (genau eine Ablehnung, Restgrad 3 = 2m/n) und 11 geometrische; mit „nehmen“ nur die 11 geometrischen. Auf den 3-regulären Graphen mit n = 60 liegt das Zellmittel (derandomisiert minus Gier) hier bei +0,30 Knoten mit Zufallszahlen und bei -0,17 mit „kleinster Nummer“. Das Vorzeichen ist nicht stabil: Über 200 neue Ziehungen der Vorrangzahlen auf denselben 30 Graphen liegt das Zellmittel zwischen -0,50 und +0,47, 100-mal über und 92-mal unter 0. Ein zweites Verfahren ist diese Folge nicht.

**Beweisgröße ist nicht Ausbeute** (je Graph 200 Züge ohne Derandomisierung): Anteil der Züge unter n²/(4m).

| Familie | Beweisgröße unter n²/(4m) | Menge nach „je Kante ein Endpunkt“ darunter | Menge nach „meiste Konflikte zuerst“ darunter |
|---|---|---|---|
| Grad 3, n = 60 | 48,2 % | 5,3 % | 3,4 % |
| Grad 6, n = 60 | 46,7 % | 13,8 % | 11,3 % |
| Grad 12, n = 60 | 47,9 % | 23,8 % | 21,1 % |
| 3-regulär, n = 60 | 40,4 % | 4,0 % | 2,4 % |
| geometrisch, n = 60 | 46,3 % | 13,8 % | 11,4 % |
| schiefe Grade, n = 60 | 50,7 % | 15,0 % | 11,4 % |
| Grad 3, n = 200 | 48,8 % | 0,2 % | 0,0 % |
| Grad 6, n = 200 | 47,4 % | 2,6 % | 1,3 % |
| Grad 12, n = 200 | 51,5 % | 10,2 % | 7,3 % |
| 3-regulär, n = 200 | 52,8 % | 0,3 % | 0,1 % |
| geometrisch, n = 200 | 47,3 % | 2,5 % | 1,5 % |
| schiefe Grade, n = 200 | 43,4 % | 1,3 % | 0,4 % |

**Die Falle ist eine Frage der Reihenfolge.** Blockkette K6–I6–…–K6 (33 Blöcke, benachbarte vollständig verbunden, 198 Knoten, 1 407 Kanten), größte unabhängige Menge 96. 30 Nummerierungen, Zufallsfolge 300 Läufe; Vorrang bei gleichem Restgrad zufällig.

| Verfahren | Läufe | Mittel | Median | kleinste bis größte | 96 erreicht |
|---|---|---|---|---|---|
| Mindestgrad-Gier | 30 | 17,0 | 17 | 17 bis 17 | 0 von 30 |
| Mindestgrad-Gier, beste von 100 | 30 | 17,0 | 17 | 17 bis 17 | 0 von 30 |
| derandomisiert, kleinster Restgrad zuerst | 30 | 17,0 | 17 | 17 bis 17 | 0 von 30 |
| derandomisiert, Nummernfolge blockweise | 1 | 17,0 | 17 | 17 bis 17 | 0 von 1 |
| derandomisiert, einmal nach Grad | 30 | 86,0 | 86 | 86 bis 86 | 0 von 30 |
| schlichte Gier in derselben Gradfolge | 30 | 86,0 | 86 | 86 bis 86 | 0 von 30 |
| derandomisiert, Zufallsfolge | 300 | 89,8 | 91 | 70 bis 96 | 69 von 300 |
| Zufallsgier, ein Lauf | 30 | 49,3 | 47 | 25 bis 86 | 0 von 30 |
| Zufallsgier, bester von 100 | 30 | 85,6 | 85 | 75 bis 96 | 5 von 30 |
| (1,2)-Tausch ab der Mindestgrad-Gier | 30 | 17,0 | 17 | 17 bis 17 | 0 von 30 |
| iterierte (1,2)-Suche mit Störung ab derselben Lösung | 30 | 96,0 | 96 | 96 bis 96 | 30 von 30 |

Die iterierte Suche (eigener vereinfachter Nachbau) brauchte im Median 1, höchstens 7 Störungen. Die derandomisierte Mindestgrad-Folge ist hier die Gier selbst, weil der kleinste Restgrad in jedem Schritt höchstens 11 < 2m/n = 469/33 ≈ 14,2 ist: Die Schwelle greift nicht. Die Gier landet bei 17, weil eine Clique am Ende der Kette Grad 11 hat und jeder unabhängige Block Grad 12. Nimmt sie dort einen Knoten, fallen die Clique und der Nachbarblock weg, und die nächste Clique liegt am Ende, wieder mit Grad 11: ein Knoten je Clique, 17 Cliquen.

**Kontrolle ohne Schätzer.** In denselben 300 Zufallsfolgen nimmt eine Gier zuerst einen Knoten nur, wenn sein Grad im ganzen Graphen unter 2m/n liegt, und füllt danach auf: Median 91, Mittel 90,9, 86 bis 96, 96 in 76 von 300 Läufen (derandomisiert, Zeile oben: Median 91, Mittel 89,8, 69 von 300). Dass die Zufallsfolge der Falle entgeht, liegt also nicht allein am schrittweisen Festlegen.

**Die Falle ist zerbrechlich.** Jede Kante mit Wahrscheinlichkeit ε gestrichen (die 96er-Menge bleibt unabhängig; das Optimum ist dann mindestens 96, nicht berechnet), 300 Instanzen je ε. Je Verfahren: Median; kleinste bis größte; Zahl der Instanzen mit mindestens 90.

| ε | gestrichene Kanten (Mittel) | Mindestgrad-Gier | derandomisiert, Zufallsfolge |
|---|---|---|---|
| 0 % | 0,0 | 17; 17 bis 17; 0 | 91; 64 bis 96; 190 |
| 0,5 % | 6,9 | 92; 17 bis 96; 184 | 91; 64 bis 96; 184 |
| 1 % | 13,8 | 92; 22 bis 96; 219 | 91; 66 bis 96; 181 |
| 2 % | 28,0 | 93; 72 bis 96; 249 | 91; 73 bis 96; 191 |
| 5 % | 70,2 | 96; 73 bis 96; 255 | 88,5; 67 bis 96; 146 |
| 10 % | 141,2 | 96; 81 bis 96; 277 | 88; 67 bis 96; 124 |
| 20 % | 282,3 | 96; 77 bis 96; 289 | 82; 56 bis 96; 36 |

## Rechenaufwand der App

Größte Rechnungen je Teil (gezählt); Laufzeiten sind Richtwerte von einem Entwicklungsrechner, auf Streamlit Cloud nicht gemessen.

| Teil | größte Rechnung | Richtwert |
|---|---|---|
| Treppe, n ≤ 10 | Verteilung über alle Reihenfolgen als Zustandsrekursion: höchstens 3^10 = 59 049 Teilbelegungen (statt 10! Reihenfolgen) | bis 0,5 s |
| Würfe | k = 10 000 mal m Kantenvergleiche, dicht rund 2,5 · 10^7 | unter 0,1 s |
| Reihenfolgen | 100 Folgen je Seitenregel (bis 3 Regeln), 20 Starts Lokalsuche, 2 000 Tabu-Züge mit je 100 geprüften Knoten | bis 0,2 s |
| Kleiner Raum | 128 Punkte, 100 Vergleichsnummerierungen, 6 400 freie Würfe | unter 0,1 s |
| Löschen | 1 000 Züge mit je n ≤ 200 Knoten | bis 0,3 s |

## Ehrliche Grenzen

* Gemessen auf ungewichteten Graphen der genannten Familien mit n = 100 (Reihenfolgen); andere Größen nicht. Das Optimum der Zufallsfamilien ist unbekannt, verglichen werden nur Verfahren untereinander.
* Die Tabu-Suche (Sperrdauer wie oben) ist nicht neu abgestimmt; Lokalsuche mit „erstem Zug“ wurde nicht gemessen. Tabu mit 100 und 200 Zügen und „adaptiv + Nachbessern“ nur auf Grad 4, Grad 10 und dicht.
* Bei den Tori und dem Dreiecksgitter wechselt nur die Nummerierung, nicht der Graph; die Standardfehler dort messen Nummerierung und Zufall der Verfahren.
* Stärkere Gierregeln für unabhängige Mengen sind nicht gemessen. Der Vergleich beim Löschen gilt für die genannten Varianten auf den genannten Familien.
* Laufzeiten hängen an der Umsetzung; deshalb zählt die Seite Einträge und Auswertungen.

## Tests

367 Tests; in einem Prozess (Befehl der CI) rund fünf Minuten auf einem Entwicklungsrechner.

* **Einheiten und Handwerte** (`test_algorithm.py`), **Randfälle** (`test_edge_cases.py`), **Zufall** (`test_rng.py`, bitgleich zur Vorlage), **Determinismus** in einem zweiten Prozess (`test_determinismus.py`).
* **Orakel** (`test_oracle_maxcut_und_loeschen.py`): eigene Rechenwege mit Aufzählung und Brüchen, networkx nur hier.
* **Verdikte** (`test_verdicts.py`): jeder Fall an Handwerten, alle Gleichheiten, danach das Reglerraster.
* **Messungen** (`test_claims.py`): jede Tabellenzeile gegen die eingefrorene Datei, Stichprobe der Messreihen neu gerechnet.
* **App** (`test_app.py`, `test_layout.py`, `test_presets.py`, `test_hidden_widget_state.py`, `test_pdf.py`, `test_footer.py`, `test_runtime_imports.py`, `test_modul_frisch.py`).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `ewv_graph.py` | Graphen, Erzeuger, Eigenschaften, Zufallsströme |
| `ewv_maxcut.py` | Seitenregel, Reihenfolgen, Verfahren, Lokalsuche, Tabu, Würfe, exakte Verteilungen |
| `ewv_space.py` | Kleiner Stichprobenraum |
| `ewv_deletion.py` | Erst ziehen, dann löschen; Gier; Kontrollen; Tauschsuche |
| `ewv_scenario.py` | Instanzen aus Reglern und Zufalls-Seed |
| `ewv_evaluation.py` | Kennzahlen und Verdikte (reine Funktionen) |
| `ewv_texte.py` | Zahlen in deutscher Schreibweise |
| `ewv_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `ewv_pdf_export.py` | PDF der Treppe und der Werte |
| `ewv_constants.py`, `ewv_presets.py`, `ewv_layout.py` | Grenzen, Presets, Permalink, fester Kopf |
| `ewv_rng.py`, `ewv_rng_np.py` | SplitMix64 (Kopie der Vorlage) und numpy-Baustein |
| `ewv_messungen.json`, `tools/ewv_make_messungen.py` | eingefrorene Messreihen und ihre Erzeugung |
| `modul_frisch.py` | Hilfsmodule nach einem Update neu laden |
| `tests/` | siehe oben |

## Bewusst nicht enthalten

* Netzbild mit 100 Knoten, Kante-für-Kante-Eingabe, eigene Klickreihenfolge, Tiefensuche und „Grad aufsteigend“ als Regler.
* Semidefinite Programme: Eine bessere Gütezusage relativ zum größten Schnitt (im Erwartungswert) zeigt [Kegel-MaxCut](https://sebastianhanisch-kegel-maxcut-demo.streamlit.app/).
* Pivotregeln und Folgenlängen der Lokalsuche: [Lokale Optima](https://sebastianhanisch-lokale-optima-demo.streamlit.app/).
* Reduktionen und starke Suche für unabhängige Mengen auf großen Netzen: [Lokale Suche für unabhängige Mengen](https://sebastianhanisch-mis-local-search-demo.streamlit.app/).
* Zufall mit Fehlerwahrscheinlichkeit (RP, BPP): [Zufallsverfahren](https://sebastianhanisch-zufallsverfahren-demo.streamlit.app/).
* Chernoff-Schranken und pessimistische Schätzer; dreifach unabhängige Räume; der Löschregler p (bei p = 1 zöge die Methode keine Zufallsmenge mehr); Suchverfahren als Regler auf der Falle (nur die eingefrorene Zeile).

## Quellen

| Wofür | Quelle | gelesen |
|---|---|---|
| Gierige Max-Cut-Verfahren SG, SG1 bis SG3; Beweis der Hälfte des Kantengewichts bei beliebiger Knotenfolge (nichtnegative Gewichte); SG3 wählt den Knoten mit größtem Betrag der Differenz und startet an der schwersten Kante oder an einem Knoten | Wang, Wu, Zuo, [arXiv 2312.10895](https://arxiv.org/abs/2312.10895) | die Stellen dazu im Volltext (Textauszug) |
| Zuschreibung SG3 an Kahruman, Kolotoglu, Butenko, Hicks (2007), SG an Sahni und Gonzalez (1976) | Literaturangaben derselben Arbeit | Originale nicht gelesen |
| Derandomisieren als Dekodierschritt eines neuronalen Verfahrens, am größten Schnitt eingeführt | Karalias, Loukas, [arXiv 2006.10643](https://arxiv.org/abs/2006.10643) | Einleitung und Abschnitte dazu im Volltext |
| Methode der bedingten Erwartungswerte; das Gierverfahren in fester Reihenfolge (dort Sahni und Gonzalez zugeschrieben); ein Wurf schneidet im Erwartungswert die Hälfte | Williamson, Shmoys, [The Design of Approximation Algorithms](https://www.designofapproxalgs.com/) | Satz 5.3, Abschnitt 5.2, Übung 5.2, Anmerkungen zu Kapitel 5, Satz 6.9 (0,878) |
| Die Mindestgrad-Gier erreicht Σ 1/(deg v + 1) (Wei 1981) | Sakai, Togasaki, Yamazaki, [RIMS Kôkyûroku 1093 (1999), 45–50](https://repository.kulib.kyoto-u.ac.jp/server/api/core/bitstreams/9f3fee68-86c7-4bba-a2c9-a0054832ef0a/content) | Abschnitt 3; Wei (1981) selbst nicht gelesen |
| Name Caro-Wei-Schranke | Joret, Petit, [arXiv 2403.17568](https://arxiv.org/abs/2403.17568) | Einleitung |

Die Aussagen zu den paarweise unabhängigen Bits und zur Löschmethode begründen der Formelteil der App und die Tests (`test_bits_paarweise_unabhaengig`, `test_loeschen_ganzzahlig_gegen_brueche_und_loescht_nie`); hier keine Neuheitsaussage. Zur Gleichstandsregel, zur Varianzformel des kleinen Raums, zur Seitenregel bei der adaptiven Folge und zur Reihenfolge bei der Löschmethode wurde nicht in der Literatur gesucht.

## Lokal ausführen

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Für Streamlit Cloud: Python 3.14.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy, pandas und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).

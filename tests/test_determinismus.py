"""Gleiche Eingaben, gleiche Ergebnisse, auch in einem zweiten Prozess mit anderer Hash-Salzung (DEMO-PLAYBOOK §1d)."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKRIPT = """
import sys
sys.path.insert(0, r"{root}")
import ewv_evaluation as E
s = E.analyse_small("zufall", 9, 50, "zufall", "zufall", 7)
l = E.analyse_large("regulaer4", "adaptiv", "zufall", 7)
r = E.analyse_space("grad4", "zufall", 7)
d = E.analyse_deletion("geometrisch", 60, "mindest", "nehmen", "0", True, 7)
k = E.analyse_deletion("kette", 200, "grad", "streng", "1", False, 7)
print(s.run.order, s.run.cut, l.values, l.passes, r.values, r.compare_best[:10], d.chosen, d.greedy, d.draws, k.chosen, k.struck)
print(E.throws("grad10", 200, 7).tolist())
"""


def _ausgabe(skript: Path, hashseed: str) -> str:
    env = dict(os.environ, PYTHONHASHSEED=hashseed, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    done = subprocess.run([sys.executable, "-X", "utf8", str(skript)], env=env, capture_output=True, text=True, encoding="utf-8",
                          timeout=240, stdin=subprocess.DEVNULL)
    assert done.returncode == 0, done.stderr[-2000:]
    return done.stdout


def test_gleiche_ergebnisse_mit_anderer_hash_salzung(tmp_path):
    skript = tmp_path / "lauf.py"
    skript.write_text(SKRIPT.format(root=ROOT), encoding="utf-8")
    erste = _ausgabe(skript, "1")
    assert len(erste) > 500
    assert erste == _ausgabe(skript, "2")

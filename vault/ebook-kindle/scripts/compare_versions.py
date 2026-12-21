"""Confronta il testo di due versioni dello stesso libro, parola per parola.

Uso: python3 -I compare_versions.py A.epub B.epub [--from "inizio" --to "fine"]

--from/--to delimitano il testo vero e proprio (prima frase del romanzo e
un pezzo dell'ultima), così presentazioni, cronologie e note delle singole
edizioni non falsano il confronto. Si possono passare anche file .txt (un
paragrafo per riga, es. prodotti da epub2text.py o da mobi2html.py + sed).

Stampa: parole di A e B, somiglianza, blocchi lunghi presenti solo in una
delle due (= pezzi mancanti) e un campione delle piccole differenze, che di
solito sono errori di OCR in una delle due ("dì"/"di", "park"/"parla").
Normalizza apostrofi, virgolette e trattini, quindi conta solo le parole.
"""
import argparse
import difflib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from epub2text import paragraphs  # noqa: E402


def load(path, start, end):
    lines = list(paragraphs(path)) if path.endswith(".epub") else open(path, encoding="utf-8").read().split("\n")
    i = next((k for k, l in enumerate(lines) if start and start in l), 0)
    j = next((k for k in range(len(lines) - 1, -1, -1) if end and end in lines[k]), len(lines) - 1)
    t = " ".join(lines[i:j + 1])
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-")):
        t = t.replace(a, b)
    return re.findall(r"\w+", t.lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    ap.add_argument("--min-block", type=int, default=12)
    o = ap.parse_args()
    A, B = load(o.a, o.start, o.end), load(o.b, o.start, o.end)
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    ops = [x for x in sm.get_opcodes() if x[0] != "equal"]
    print("parole A %d | B %d | somiglianza %.4f | blocchi diversi %d" % (len(A), len(B), sm.ratio(), len(ops)))
    big = [x for x in ops if max(x[2] - x[1], x[4] - x[3]) >= o.min_block]
    onlyA = sum(x[2] - x[1] for x in big if x[4] - x[3] < 3)
    onlyB = sum(x[4] - x[3] for x in big if x[2] - x[1] < 3)
    print("parole in blocchi lunghi solo in A: %d | solo in B: %d" % (onlyA, onlyB))
    for t, i1, i2, j1, j2 in big[:12]:
        print("  [%s] A: %s | B: %s" % (t, " ".join(A[i1:i2][:12]), " ".join(B[j1:j2][:12])))
    small = [x for x in ops if max(x[2] - x[1], x[4] - x[3]) <= 2]
    print("piccole differenze (A -> B), primi 30 di %d:" % len(small))
    print("  " + "; ".join("%s -> %s" % (" ".join(A[i1:i2]) or "∅", " ".join(B[j1:j2]) or "∅")
                           for _, i1, i2, j1, j2 in small[:30]))


if __name__ == "__main__":
    main()

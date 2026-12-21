"""Ricostruisce i paragrafi di un testo "a righe" (scansione/PDF: ogni riga stampata
è diventata un paragrafo o un a-capo) e produce un HTML pulito per ebook-convert.

Uso:
  python3 -I reflow.py righe.txt out.html --title "Titolo" [--width N]
        [--h1 "regex"] [--h2 "regex"] [--blank-breaks]

righe.txt: una riga stampata per riga, nell'ordine (estrarla dall'EPUB/HTML
con poche righe di Python: <p> per <p>, oppure dividendo sugli \\n).
Righe vuote = possibile fine paragrafo solo con --blank-breaks.

Regola: una riga chiude il paragrafo se finisce con punteggiatura forte ed è
più corta dell'88% della larghezza tipica (--width, default: 90° percentile
delle lunghezze). Una riga che comincia con "-" dopo una punteggiatura forte
apre un nuovo paragrafo (dialoghi). "paro-" + "la" si riuniscono.
--h1/--h2: regex (fullmatch) delle righe che sono titoli: diventano <h1>/<h2>
e quindi voci dell'indice con --level1-toc //h:h1 --level2-toc //h:h2.

È un'euristica: un paragrafo che finisce a riga piena si attacca al seguente.
Se esiste un'altra versione con i paragrafi giusti (anche MOBI), confronta.
"""
import argparse
import html
import re

TERM = tuple(".!?:;»\"…)’”")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--title", required=True)
    ap.add_argument("--width", type=int)
    ap.add_argument("--h1")
    ap.add_argument("--h2")
    ap.add_argument("--blank-breaks", action="store_true")
    o = ap.parse_args()
    lines = [re.sub(r"\s+", " ", l).strip() for l in open(o.src, encoding="utf-8").read().split("\n")]
    lens = sorted(len(l) for l in lines if len(l) > 20) or [70]
    width = o.width or lens[int(len(lens) * 0.9)]
    body, cur = [], []

    def flush():
        if cur:
            t = cur[0]
            for l in cur[1:]:
                t = t[:-1] + l if re.search(r"[a-zà-ù]-$", t) and not t.endswith(" -") else t + " " + l
            body.append("<p>%s</p>" % html.escape(t, quote=False))
            cur.clear()

    for l in lines:
        if not l:
            if o.blank_breaks:
                flush()
            continue
        for tag, rx in (("h1", o.h1), ("h2", o.h2)):
            if rx and re.fullmatch(rx, l):
                flush()
                body.append("<%s>%s</%s>" % (tag, html.escape(l.rstrip("."), quote=False), tag))
                break
        else:
            if cur and l.startswith("-") and cur[-1].endswith(TERM):
                flush()
            cur.append(l)
            if l.endswith(TERM) and len(l) < width * 0.88:
                flush()
    flush()
    open(o.dst, "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="utf-8"?>\n<html xmlns="http://www.w3.org/1999/xhtml" lang="it">'
        "<head><meta charset=\"utf-8\"/><title>%s</title><style>p{margin:0;text-indent:1.5em;"
        "text-align:justify}h1,h2{text-align:center;margin:2em 0 1em}</style></head><body>\n%s\n"
        "</body></html>\n" % (html.escape(o.title), "\n".join(body)))
    print("larghezza %d | paragrafi %d | titoli %d" % (
        width, sum(b.startswith("<p>") for b in body), sum(not b.startswith("<p>") for b in body)))


if __name__ == "__main__":
    main()

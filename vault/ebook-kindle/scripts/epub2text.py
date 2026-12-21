"""Testo di un EPUB, un paragrafo o titolo per riga, nell'ordine di lettura (spine).

Uso: python3 -I epub2text.py libro.epub > libro.txt
Serve per confrontare versioni (compare_versions.py) o cercare punti nel testo.
Solo libreria standard.
"""
import html
import re
import sys
import zipfile


def spine_docs(z):
    opf_path = re.search(r'full-path="([^"]+)"', z.read("META-INF/container.xml").decode()).group(1)
    base = opf_path.rsplit("/", 1)[0] + "/" if "/" in opf_path else ""
    opf = z.read(opf_path).decode("utf-8", "replace")
    items = {}
    for tag in re.findall(r"<item\b[^>]*>", opf):
        i, h = re.search(r'\bid="([^"]+)"', tag), re.search(r'\bhref="([^"]+)"', tag)
        if i and h:
            items[i.group(1)] = h.group(1)
    out = []
    for i in re.findall(r'<itemref\b[^>]*idref="([^"]+)"', opf):
        if i in items and base + items[i] in z.namelist():
            out.append(z.read(base + items[i]).decode("utf-8", "replace"))
    return out


def paragraphs(path):
    doc = "\n".join(spine_docs(zipfile.ZipFile(path)))
    for m in re.finditer(r"<(p|h[1-6])\b[^>]*>(.*?)</\1>", doc, re.S):
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m.group(2)))).strip()
        if t:
            yield t


if __name__ == "__main__":
    for line in paragraphs(sys.argv[1]):
        print(line)

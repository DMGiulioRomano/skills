"""Estrae l'HTML da un MOBI (formato 6, compressione PalmDoc o nessuna) senza calibre.

Uso: python3 -I mobi2html.py libro.mobi libro.html

Serve perché sul Mac aziendale calibre 9.x non carica Qt e il suo lettore
MOBI fallisce (ImportError QBuffer). Non gestisce HUFF/CDIC né KF8/AZW3:
in quei casi esce con un messaggio. Le immagini non vengono estratte
(restano tag <img recindex=...>); la copertina si prende altrove.
Il risultato ha ancora i tag MOBI (<mbp:pagebreak/>, <font>, attributi
height/width): ripulirlo prima di passarlo a ebook-convert.
"""
import struct
import sys


def main(src, dst):
    data = open(src, "rb").read()
    n = struct.unpack(">H", data[76:78])[0]
    offs = [struct.unpack(">I", data[78 + 8 * i:82 + 8 * i])[0] for i in range(n)] + [len(data)]
    rec = lambda i: data[offs[i]:offs[i + 1]]  # noqa: E731
    r0 = rec(0)
    comp, _, textlen, nrec, _ = struct.unpack(">HHIHH", r0[:12])
    hdrlen = struct.unpack(">I", r0[20:24])[0]
    extra = struct.unpack(">H", r0[0xF2:0xF4])[0] if hdrlen >= 0xE4 else 0
    if comp not in (1, 2):
        sys.exit("compressione %d non supportata (17480 = HUFF/CDIC)" % comp)

    def trail(b):
        flags = extra >> 1
        while flags:
            if flags & 1:
                size = 0
                for k in range(1, 5):
                    c = b[-k]
                    size |= (c & 0x7F) << (7 * (k - 1))
                    if c & 0x80:
                        break
                b = b[:-size]
            flags >>= 1
        if extra & 1:
            b = b[:-((b[-1] & 3) + 1)]
        return b

    def palmdoc(b):
        out, i = bytearray(), 0
        while i < len(b):
            c = b[i]
            i += 1
            if c == 0 or 9 <= c <= 0x7F:
                out.append(c)
            elif c <= 8:
                out += b[i:i + c]
                i += c
            elif c >= 0xC0:
                out += b" " + bytes([c ^ 0x80])
            else:
                c = (c << 8) | b[i]
                i += 1
                d, l = (c >> 3) & 0x7FF, (c & 7) + 3
                for _ in range(l):
                    out.append(out[-d])
        return bytes(out)

    dec = palmdoc if comp == 2 else bytes
    txt = b"".join(dec(trail(rec(i))) for i in range(1, nrec + 1))
    open(dst, "wb").write(txt[:textlen])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

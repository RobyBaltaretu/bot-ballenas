"""A3: extrae el texto visible de una página HTML descargada (dato no fiable) a un .txt. Uso: python -I A3_extraer_texto.py <html> <txt>"""
import sys
from html.parser import HTMLParser


class T(HTMLParser):
    def __init__(self):
        super().__init__()
        self.out, self.saltar = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.saltar += 1
        if tag in ("p", "li", "h1", "h2", "h3", "h4", "tr", "br", "div", "dt", "dd"):
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.saltar:
            self.saltar -= 1

    def handle_data(self, d):
        if not self.saltar:
            self.out.append(d)


t = T()
t.feed(open(sys.argv[1], encoding="utf-8", errors="replace").read())
texto = "".join(t.out)
lineas = [" ".join(l.split()) for l in texto.splitlines()]
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(l for l in lineas if l))

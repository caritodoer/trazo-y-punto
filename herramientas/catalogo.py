#!/usr/bin/env python3
"""Actualiza el catálogo de marcas de index.html.

Datos: temperature-blanket.com, con licencia CC BY 4.0.
  git clone --depth 1 https://github.com/jdvlpr/Temperature-Blanket-Web-App.git /ruta/copia
  python3 herramientas/catalogo.py /ruta/copia index.html
Lee los archivos como texto: no ejecuta nada de esa copia.
"""
import json, re, sys
from pathlib import Path

GROSOR = {'t': '0', 'c': '0', 'l': '0', 'lf': '1', 'f': '1', 's': '2', 'd': '3', 'w': '4', 'a': '4', 'b': '5', 'sb': '6', 'j': '7'}
TEXTO = r"""(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")"""


def campo(t, nombre):
    m = re.search(r'(?<![\w])' + nombre + r':\s*' + TEXTO, t)
    return re.sub(r'\\(.)', r'\1', m[1] if m[1] is not None else m[2]).strip() if m else ''


def convertir(copia):
    base, marcas, cuenta = Path(copia) / 'src/lib/data/yarns', [], {'leidos': 0, 'retirados': 0, 'repetidos': 0}
    for marca in sorted(base.iterdir()):
        if not (marca / 'yarns.ts').exists():
            continue
        lineas = []
        for d in sorted(p for p in marca.iterdir() if (p / 'yarn.ts').exists()):
            ficha, texto = (d / 'yarn.ts').read_text('utf-8'), (d / 'colorways.ts').read_text('utf-8')
            m = re.search(r'skein:\s*\{\s*grams:\s*([\d.]+),\s*yards:\s*([\d.]+)', ficha)
            fuentes, vistos = [], set()
            for g in re.split(r'(?=\bsource:\s*\{)', texto)[1:]:
                cab, _, cuerpo = g.partition('colors:')
                colores = []
                for c in re.findall(r'\{[^{}]*\}', cuerpo):
                    hexa, nombre = campo(c, 'hex').lower(), re.sub(r'\s+', ' ', campo(c, 'name')).replace('|', '/')
                    if not re.fullmatch(r'#[0-9a-f]{6}', hexa) or not nombre:
                        raise SystemExit(f'No entiendo este color de {d}: {c}')
                    cuenta['leidos'] += 1
                    if 'unlisted:' in cab:
                        cuenta['retirados'] += 1
                    elif (hexa, nombre) in vistos:
                        cuenta['repetidos'] += 1
                    else:
                        vistos.add((hexa, nombre))
                        colores.append(hexa[1:] + nombre)
                url = campo(cab, 'href')
                if colores:
                    fuentes.append([url if url.startswith('https://') and 'unavailable:' not in cab else '', '|'.join(colores)])
            if fuentes:
                lineas.append([campo(ficha, 'name'), GROSOR.get(campo(ficha, 'weightId'), ''), float(m[1]) if m else 0, round(float(m[2]) * 0.9144) if m else 0, fuentes])
        if lineas:
            marcas.append([campo((marca / 'yarns.ts').read_text('utf-8'), 'name'), lineas])
    total = sum(len(f[1].split('|')) for _, ls in marcas for l in ls for f in l[4])
    print(cuenta, 'quedan', total, 'de', len(marcas), 'marcas y', sum(len(l) for _, l in marcas), 'líneas')
    return marcas


if __name__ == '__main__':
    datos = json.dumps(convertir(sys.argv[1]), ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('.0,', ',')
    pagina = Path(sys.argv[2])
    s, n = re.subn(r'(<script type="application/json" id="datos-catalogo">).*?(</script>)', lambda m: m[1] + datos + m[2], pagina.read_text('utf-8'), flags=re.S)
    assert n == 1, 'No encuentro el sitio del catálogo en la página'
    pagina.write_text(s, 'utf-8')
    print(len(datos), 'caracteres')

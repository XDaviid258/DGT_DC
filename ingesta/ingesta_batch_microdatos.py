"""Ingesta baja frecuencia (batch): microdatos anuales de accidentes con víctimas (DGT en cifras).
Localiza en la página del dataset los enlaces de descarga (zip/xlsx/csv/txt) y los descarga.
Uso: python ingesta/ingesta_batch_microdatos.py --listar
     python ingesta/ingesta_batch_microdatos.py --descargar
"""
import argparse, pathlib, re, urllib.parse
import requests

PAGINA = ("https://www.dgt.es/menusecundario/dgt-en-cifras/dgt-en-cifras-resultados/"
          "dgt-en-cifras-detalle/Ficheros-de-microdatos-de-accidentes-con-victimas-2024/")
EXT = (".zip", ".xlsx", ".xls", ".csv", ".txt")

def enlaces(pagina=PAGINA):
    r = requests.get(pagina, timeout=30, headers={"User-Agent": "bigdata-curso-dgt/0.1"})
    r.raise_for_status()
    hrefs = re.findall(r'href=["\']([^"\']+)["\']', r.text, flags=re.I)
    urls = {urllib.parse.urljoin(pagina, h) for h in hrefs if h.lower().split("?")[0].endswith(EXT)}
    return sorted(urls)

def descargar(url, destino="data/raw/microdatos"):
    d = pathlib.Path(destino); d.mkdir(parents=True, exist_ok=True)
    f = d / pathlib.Path(urllib.parse.urlparse(url).path).name
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(f, "wb") as out:
            for chunk in r.iter_content(1 << 20):
                out.write(chunk)
    return f

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--listar", action="store_true")
    ap.add_argument("--descargar", action="store_true")
    ap.add_argument("--pagina", default=PAGINA)
    a = ap.parse_args()
    urls = enlaces(a.pagina)
    for u in urls:
        print(u)
        if a.descargar:
            print("  ->", descargar(u))
    if not urls:
        print("No se encontraron enlaces directos: revisar la página a mano.")

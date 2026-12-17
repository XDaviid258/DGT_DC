"""Ingesta alta frecuencia: incidencias DATEX II de la DGT (NAP), pull cada 5 min.
Uso:  python ingesta/ingesta_streaming_datex2.py --once
      python ingesta/ingesta_streaming_datex2.py --interval 300
Guarda el XML crudo (data/raw/datex2/) y un resumen JSONL con los campos clave.
"""
import argparse, datetime as dt, json, pathlib, sys, time
import requests
import xml.etree.ElementTree as ET

URL = "https://nap.dgt.es/datex2/v3/dgt/SituationPublication/datex2_v37.xml"
XSI_TYPE = "{http://www.w3.org/2001/XMLSchema-instance}type"
def local(tag):
    return tag.rsplit("}", 1)[-1]

def fetch(url=URL, timeout=30):
    r = requests.get(url, timeout=timeout, headers={"User-Agent": "bigdata-curso-dgt/0.1"})
    r.raise_for_status()
    return r.content

def _punto(el):
    """Extrae coordenadas y datos administrativos de un punto TPEG (from/to)."""
    d = {}
    for x in el.iter():
        ln = local(x.tag); t = (x.text or "").strip()
        if t and ln in ("latitude", "longitude", "kilometerPoint", "municipality", "province", "autonomousCommunity"):
            d.setdefault(ln, t)
    return d

def parse(xml_bytes):
    """DATEX II v3.x (formato real DGT): un dict por situationRecord, independiente de namespaces."""
    root = ET.fromstring(xml_bytes)
    out = []
    for sit in root.iter():
        if local(sit.tag) != "situation":
            continue
        for el in sit:
            if local(el.tag) != "situationRecord":
                continue
            reg = {"situacion_id": sit.get("id"), "id": el.get("id"), "version": el.get("version"),
                   "tipo": (el.get(XSI_TYPE) or "").split(":")[-1]}
            simples = {"situationRecordCreationTime": "creada", "situationRecordVersionTime": "version_ts",
                       "probabilityOfOccurrence": "probabilidad", "validityStatus": "estado",
                       "overallStartTime": "inicio", "overallEndTime": "fin", "sourceIdentification": "fuente",
                       "causeType": "causa", "roadName": "carretera", "roadDestination": "destino"}
            for x in el.iter():
                ln = local(x.tag); t = (x.text or "").strip()
                if t and ln in simples:
                    reg.setdefault(simples[ln], t)
            for hijo in el:                      # subtipo: p.ej. roadOrCarriagewayOrLaneManagementType
                ln = local(hijo.tag)
                if ln.endswith("Type") and ln != "causeType" and (hijo.text or "").strip():
                    reg["subtipo"] = hijo.text.strip(); break
            for x in el.iter():                  # detalle de la causa (roadworks, ...)
                if local(x.tag) == "detailedCauseType":
                    for y in x.iter():
                        if y is not x and (y.text or "").strip():
                            reg["causa_detalle"] = y.text.strip(); break
            for x in el.iter():                  # tramo: puntos from / to
                ln = local(x.tag)
                if ln in ("from", "to"):
                    p = _punto(x)
                    pre = "ini" if ln == "from" else "fin"
                    for k, v in p.items():
                        reg[f"{k}_{pre}"] = v
            # lat/lon únicas para el mapa: punto de inicio, o el final si falta
            for c in ("latitude", "longitude"):
                reg["lat" if c == "latitude" else "lon"] = reg.get(f"{c}_ini") or reg.get(f"{c}_fin")
            reg = {k: v for k, v in reg.items() if v is not None}
            out.append(reg)
    return out

RDF_ABOUT = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}about"
RDF_RES = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}resource"

def parse_rdf(xml_bytes):
    """Parser del formato LOD/RDF: cada incidente es un elemento hijo de rdf:RDF cuyo
    nombre es el tipo (p.ej. EnvironmentalObstruction) y cuyo rdf:about contiene /SituationRecord/."""
    root = ET.fromstring(xml_bytes)
    out = []
    for el in root:
        about = el.get(RDF_ABOUT) or ""
        if "/SituationRecord/" not in about:
            continue
        reg = {"id": about.rsplit("/", 1)[-1], "tipo": local(el.tag)}
        for sub in el.iter():
            ln = local(sub.tag)
            res = (sub.get(RDF_RES) or "").split("#")[-1]
            txt = (sub.text or "").strip()
            if ln == "situationRecordCreationTime" and txt: reg.setdefault("creada", txt)
            elif ln == "inXSDDateTime" and txt: reg.setdefault("inicio", txt)
            elif ln == "hasValidityStatus" and res: reg.setdefault("estado", res)
            elif ln == "hasProbabilityOfOccurrence" and res: reg.setdefault("probabilidad", res)
            elif ln.startswith("has") and ln.endswith("Enum") and res: reg.setdefault("subtipo", res)
            elif ln in ("lat", "latitude") and txt: reg.setdefault("lat", txt)
            elif ln in ("long", "lon", "longitude") and txt: reg.setdefault("lon", txt)
        out.append(reg)
    return out

def guardar(xml_bytes, registros, base="data/raw/datex2"):
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = pathlib.Path(base); d.mkdir(parents=True, exist_ok=True)
    (d / f"datex2_{ts}.xml").write_bytes(xml_bytes)
    with open(d / "resumen.jsonl", "a", encoding="utf-8") as f:
        for r in registros:
            r["ingestado_utc"] = ts
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return ts

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--interval", type=int, default=300, help="segundos (la fuente se actualiza cada 5 min)")
    ap.add_argument("--url", default=URL)
    ap.add_argument("--formato", choices=["datex", "rdf"], default="datex")
    a = ap.parse_args()
    while True:
        try:
            xml = fetch(a.url)
            regs = parse_rdf(xml) if a.formato == "rdf" else parse(xml)
            ts = guardar(xml, regs)
            print(f"[{ts}] {len(xml)/1024:.0f} KB, {len(regs)} situationRecord")
        except Exception as e:
            print("ERROR:", e, file=sys.stderr)
        if a.once:
            break
        time.sleep(a.interval)

if __name__ == "__main__":
    main()

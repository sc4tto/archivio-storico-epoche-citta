#!/usr/bin/env python3
"""Build a read-only classification review queue from the published catalog."""
import argparse
import html
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))
def clean(value):
    return html.unescape(re.sub(r"<[^>]*>", "", value)).strip()
def build(root):
    rules = load(root/"strumenti/regole_letterarie_v050.json")["regole"]
    geo = load(root/"strumenti/registro_geografico_v040.json")["centri"]
    known = {}
    for center in geo:
        p = root/center["id"]/"dati/07_patrimonio_letterario.json"
        if p.is_file():
            for work in load(p)["opere"]:
                known.setdefault(work["id"], []).append({"centro":center["id"],"epoca":center["epoca_id"],"tipo":"contesto_culturale_preliminare","fonte":p.relative_to(root).as_posix()})
    rows = []
    seen = set()
    for path in sorted((root/"letteratura/tradizioni").glob("*.html")):
        markup = path.read_text(encoding="utf-8-sig")
        tid = path.stem
        rule = rules[tid]
        title = clean(re.search(r"<h1>(.*?)</h1>", markup,re.S)[1])
        pattern = r'<a href="../opere/(LET-[0-9a-f]{14})\.html"><span class="index-content"><strong>(.*?)</strong><span>(.*?)</span>'
        matches = re.findall(pattern,markup,re.S)
        for oid, name, metadata in matches:
            if oid in seen:
                raise ValueError("ID duplicato: "+oid)
            seen.add(oid)
            if not (root/"letteratura/opere"/(oid+".html")).is_file():
                raise FileNotFoundError(oid)
            proposals = sorted({(c["epoca_id"], c["macroregione"]) for c in geo
                if c["epoca_id"] in rule["epoche_da_esaminare"] and any(
                    re.sub(r"^\d+_", "", c["macroregione"]).startswith(prefix)
                    for prefix in rule["macroregioni_prefissi"])})
            rows.append({"id":oid,"titolo":clean(name),"tradizione_id":tid,"tradizione":title,
                "attribuzione_repertorio":clean(metadata).rsplit(" — ",1)[0],
                "relazioni_esistenti":known.get(oid,[]),
                "area_culturale_proposta":rule["area_culturale"],
                "finestre_ricerca":rule["epoche_da_esaminare"],
                "macroregioni_candidate":[{"epoca":e,"macroregione":m} for e,m in proposals],
                "data_composizione":None,"luogo_composizione":None,
                "stato":"contesto_preliminare_esistente" if oid in known else "da_verificare",
                "fonte_regola":"strumenti/regole_letterarie_v050.json#"+tid})
    actual = {p.stem for p in (root/"letteratura/opere").glob("LET-*.html")}
    if seen != actual or not set(known).issubset(seen):
        raise ValueError("Inventario incoerente con le pagine o relazioni esistenti")
    research_path=root/"strumenti/approfondimenti_letterari_v051.json"
    research=load(research_path)["opere"] if research_path.is_file() else {}
    if not set(research).issubset(seen):
        raise ValueError("Approfondimenti con ID sconosciuto")
    for row in rows:
        record=research.get(row["id"])
        if record:
            if record["titolo"] != row["titolo"]:
                raise ValueError("Titolo non coincidente: "+row["id"])
            row["approfondimento_storico"]=record
    return {"versione":"0.5.10","nota":"Proposte di ricerca, non classificazioni storiche validate.","conteggi":dict(Counter(r["stato"] for r in rows)),"approfondimenti":len(research),"opere":rows}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--export",type=Path)
    args=parser.parse_args()
    result=build(args.root.resolve())
    print("Voci:",len(result["opere"]),result["conteggi"])
    if args.export:
        args.export.parent.mkdir(parents=True,exist_ok=True)
        args.export.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return 0
if __name__=="__main__":
    raise SystemExit(main())

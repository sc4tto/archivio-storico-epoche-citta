#!/usr/bin/env python3
"""Bibliographic inventory: exact URL deduplication, not historical verification."""
import argparse
import json
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit
from classificatore_letterario_v050 import ROOT, build
from grafo_letterario_v060 import key

def registry(root):
    catalog=build(root)
    sources={}
    links=[]
    gaps=[]
    for row in catalog["opere"]:
        oid=row["id"]
        record=row.get("approfondimento_storico")
        if not record:
            gaps.append({"opera":oid,"titolo":row["titolo"],"stato":"contesto_geografico_senza_ricerca_individuale"})
            continue
        if not record["fonti"]:
            gaps.append({"opera":oid,"titolo":row["titolo"],"stato":"senza_riferimenti"})
        for i,ref in enumerate(record["fonti"]):
            url=ref["url"]
            u=urlsplit(url)
            if u.scheme!="https" or not u.hostname or u.username or u.password:
                raise ValueError("URL non ammesso: "+url)
            sid=key("FONTE",url)
            s=sources.setdefault(sid,{"id":sid,"url":url,"dominio":u.hostname,"denominazioni":set(),"opere":set(),"tipo_documentale":"da_classificare","verifica_accessibilita":"non_eseguita","verifica_contenuto":"non_eseguita"})
            s["denominazioni"].add(ref["ente"])
            s["opere"].add(oid)
            links.append({"opera":oid,"fonte":sid,"indice":i,"provenienza":"strumenti/approfondimenti_letterari_v051.json#"+oid,"metadati_originali":ref,"tipo_evidenza":record["tipo_evidenza"],"pertinenza":"da_verificare"})
    for s in sources.values():
        for k in ("denominazioni","opere"):
            s[k]=sorted(s[k])
    return {"versione":"0.7.0","nota":"Deduplicazione per URL esatto; nessuna verifica HTTP o scientifica effettuata. Le date dichiarate nei dati originali sono conservate, non certificate.","fonti":sorted(sources.values(),key=lambda x:x["id"]),"collegamenti":links,"lacune":gaps,"conteggi":{"fonti":len(sources),"riferimenti":len(links),"opere_con_riferimenti":len({l["opera"] for l in links}),"lacune":dict(Counter(g["stato"] for g in gaps))}}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--export",type=Path)
    a=p.parse_args()
    result=registry(a.root.resolve())
    if a.export:
        a.export.parent.mkdir(parents=True,exist_ok=True)
        a.export.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result["conteggi"],ensure_ascii=False))
if __name__=="__main__":
    main()

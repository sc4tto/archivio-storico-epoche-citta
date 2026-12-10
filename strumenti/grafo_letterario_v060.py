#!/usr/bin/env python3
"""Deterministic, provenance-aware literary graph; candidates are not facts."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from classificatore_letterario_v050 import build, load, ROOT

def key(kind, *parts):
    return kind + ":" + hashlib.sha256(json.dumps(parts,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()[:24]

def graph(root):
    catalog=build(root)
    geo={c["id"]:c for c in load(root/"strumenti/registro_geografico_v040.json")["centri"]}
    nodes={}
    edges={}
    def node(id,kind,label,**extra):
        value={"id":id,"tipo":kind,"label":label,**extra}
        if id in nodes and nodes[id]!=value:
            raise ValueError("Nodo incoerente: "+id)
        nodes[id]=value
        return id
    def edge(origin,target,kind,status,source,**extra):
        id=key("REL",origin,target,kind,status,source,extra)
        edges[id]={"id":id,"da":origin,"a":target,"tipo":kind,"stato":status,"provenienza":source,**extra}
    def epoch(e):
        if e not in {c["epoca_id"] for c in geo.values()}:
            raise ValueError("Epoca sconosciuta: "+e)
        return node("EPOCA:"+e,"epoca",e)
    for row in catalog["opere"]:
        oid=node(row["id"],"opera",row["titolo"],pagina="letteratura/opere/"+row["id"]+".html")
        origin="letteratura/tradizioni/"+row["tradizione_id"]+".html"
        tid=node("TRAD:"+row["tradizione_id"],"tradizione",row["tradizione"],pagina=origin)
        edge(oid,tid,"appartiene_al_repertorio","dato_catalogo",origin)
        attribution=row["attribuzione_repertorio"]
        if attribution and attribution!="Attribuzione da verificare":
            aid=node(key("ATTRIBUZIONE",attribution),"attribuzione",attribution)
            edge(oid,aid,"attribuzione_repertorio","preliminare",origin)
        for link in row["relazioni_esistenti"]:
            c=geo[link["centro"]]
            cid=node(key("CENTRO",c["id"]),"centro",c["nome"],registro_id=c["id"],pagina=c.get("pagina"))
            edge(oid,cid,"contesto_culturale","preliminare",link["fonte"])
            edge(cid,epoch(c["epoca_id"]),"centro_in_epoca","dato_registro","strumenti/registro_geografico_v040.json")
        for e in row["finestre_ricerca"]:
            edge(oid,epoch(e),"finestra_ricerca","candidato",row["fonte_regola"])
        for c in row["macroregioni_candidate"]:
            mid=node(key("MACRO",c["epoca"],c["macroregione"]),"macroregione",c["macroregione"],epoca=c["epoca"])
            edge(oid,mid,"macroregione_candidata","candidato",row["fonte_regola"])
        r=row.get("approfondimento_storico")
        if not r:
            continue
        provenance="strumenti/approfondimenti_letterari_v051.json#"+oid
        rid=node("RICERCA:"+oid,"record_ricerca",r["titolo"],cronologia=r["cronologia"],tipo_evidenza=r["tipo_evidenza"],stato=r["stato"])
        edge(oid,rid,"ha_record_ricerca",r["stato"],provenance)
        for e in r["epoche_documentate_o_proposte"]:
            edge(rid,epoch(e),"epoca_evidenza","preliminare",provenance,tipo_evidenza=r["tipo_evidenza"])
        for source in r["fonti"]:
            url=source["url"]
            if urlsplit(url).scheme!="https" or not urlsplit(url).hostname:
                raise ValueError("URL non valido: "+url)
            sid=node(key("FONTE",url),"fonte",url,url=url)
            edge(rid,sid,"riferimento_bibliografico","da_verificare",provenance,metadati=source)
    for e in edges.values():
        if e["da"] not in nodes or e["a"] not in nodes:
            raise ValueError("Relazione orfana")
    return {"versione":"0.6.0","nota":"Grafo di catalogo e ricerca: nessuna relazione di composizione, rappresentazione o ambientazione viene dedotta automaticamente. Gli URL non sono certificati dal test.", "nodi":sorted(nodes.values(),key=lambda x:x["id"]),"relazioni":sorted(edges.values(),key=lambda x:x["id"]),"conteggi":{"nodi":dict(Counter(n["tipo"] for n in nodes.values())),"relazioni":dict(Counter(e["tipo"] for e in edges.values()))}}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--export",type=Path)
    p.add_argument("--opera")
    a=p.parse_args()
    g=graph(a.root.resolve())
    if a.opera:
        if a.opera not in {n["id"] for n in g["nodi"] if n["tipo"]=="opera"}:
            p.error("Opera non trovata")
        ids={a.opera}
        links=[e for e in g["relazioni"] if e["da"]==a.opera]
        ids.update(e["a"] for e in links)
        extra=[e for e in g["relazioni"] if e["da"] in ids and e not in links]
        links+=extra
        ids.update(e["a"] for e in extra)
        g={"opera":a.opera,"nodi":[n for n in g["nodi"] if n["id"] in ids],"relazioni":links}
    if a.export:
        a.export.parent.mkdir(parents=True,exist_ok=True)
        a.export.write_text(json.dumps(g,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(g.get("conteggi",{"nodi":len(g["nodi"]),"relazioni":len(g["relazioni"])}),ensure_ascii=False))
if __name__=="__main__":
    main()

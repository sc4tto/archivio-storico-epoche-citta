#!/usr/bin/env python3
"""Local-only materials inventory. No upload, no copy, no automatic approval."""
import argparse
import hashlib
import json
import mimetypes
import os
import re
from collections import Counter
from pathlib import Path
from classificatore_letterario_v050 import ROOT, build, load

ID=re.compile(r"LET-[0-9a-f]{14}")
def sha256(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()
def junction(path):
    return path.is_symlink() or getattr(path,"is_junction",lambda:False)()
def walk(root):
    for base,dirs,files in os.walk(root,followlinks=False):
        p=Path(base)
        dirs[:]=sorted(d for d in dirs if not d.startswith(".") and not junction(p/d))
        yield p,dirs,sorted(files)
def scan(archive, known):
    archive=archive.resolve(strict=True)
    if not archive.is_dir():
        raise ValueError("Archivio non valido")
    rows=[]
    issues=[]
    found=set()
    for folder,dirs,files in walk(archive):
        if "scheda.json" not in files:
            continue
        dirs_snapshot=dirs[:]
        dirs[:]=[]
        rel=folder.relative_to(archive).as_posix()
        try:
            if junction(folder/"scheda.json"):
                raise ValueError("scheda simbolica")
            card=load(folder/"scheda.json")
            if not isinstance(card,dict):
                raise ValueError("scheda non oggetto")
            declared=card.get("id") or card.get("id_opera") or card.get("opera_id")
            named=ID.match(folder.name)
            named=named.group(0) if named else None
            if declared and named and declared!=named:
                raise ValueError("ID scheda e cartella discordanti")
            oid=declared or named
            if not isinstance(oid,str) or not ID.fullmatch(oid) or oid not in known:
                raise ValueError("ID assente o non presente nel catalogo")
            if oid in found:
                issues.append({"cartella":rel,"motivo":"ID opera presente in piu cartelle"})
            found.add(oid)
        except (OSError,ValueError,TypeError) as e:
            issues.append({"cartella":rel,"motivo":str(e)})
            continue
        for category in dirs_snapshot:
            if category.startswith("_"):
                # underscore-prefixed category directories are allowed
                pass
            for sub,children,names in walk(folder/category):
                for name in names:
                    path=sub/name
                    if name.startswith(".") or name.lower() in {"readme.md","scheda.json","desktop.ini","thumbs.db"}:
                        continue
                    if junction(path) or not path.is_file():
                        continue
                    try:
                        before=path.stat()
                        digest=sha256(path)
                        after=path.stat()
                        if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):
                            raise ValueError("file modificato durante la scansione")
                        rows.append({"opera":oid,"categoria":category,"percorso_relativo":path.relative_to(archive).as_posix(),"nome":name,"formato":mimetypes.guess_type(name)[0] or "application/octet-stream","byte":after.st_size,"sha256":digest,"diritti":"da_verificare","pubblicazione":"privato","provenienza":"archivio_locale"})
                    except (OSError,ValueError) as e:
                        issues.append({"file":path.relative_to(archive).as_posix(),"motivo":str(e)})
    rows.sort(key=lambda r:r["percorso_relativo"])
    counts=Counter(r["sha256"] for r in rows)
    return {"versione":"0.8.0","riservato":True,"nota":"Inventario locale. Non pubblicare questo file: contiene nomi e percorsi privati. Nessun materiale autorizzato automaticamente.","materiali":rows,"problemi":issues,"opere_non_trovate":sorted(set(known)-found),"conteggi":{"opere_trovate":len(found),"opere_con_materiali":len({r["opera"] for r in rows}),"file":len(rows),"impronte_distinte":len(counts),"copie_ripetute":len(rows)-len(counts),"pubblicabili":0}}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",required=True,type=Path)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--export",type=Path,required=True)
    a=p.parse_args()
    root=a.root.resolve()
    target=a.export.resolve()
    if target.is_relative_to(root) or any((parent/".git").exists() for parent in target.parents):
        p.error("Esportazione privata vietata dentro repository Git")
    known={r["id"] for r in build(root)["opere"]}
    result=scan(a.archive,known)
    target.parent.mkdir(parents=True,exist_ok=True)
    # Exclusive creation prevents overwriting an existing inventory.
    with target.open("x",encoding="utf-8") as out:
        json.dump(result,out,ensure_ascii=False,indent=2)
        out.write("\n")
    print(json.dumps(result["conteggi"],ensure_ascii=False))
if __name__=="__main__":
    main()

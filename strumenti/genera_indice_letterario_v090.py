#!/usr/bin/env python3
"""Genera l'indice pubblico e filtrabile delle opere letterarie.

Il generatore lavora solo sui dati già presenti nel repository. Non ricerca,
non deduce e non sostituisce date o luoghi mancanti: le informazioni assenti
restano esplicitamente tali nell'interfaccia pubblica.
"""
import argparse
import html
import json
import re
from collections import Counter
from pathlib import Path

from classificatore_letterario_v050 import ROOT, build


def text(value):
    return "" if value is None else str(value).strip()


def page_metadata(root, work_id):
    """Estrae solo autore, gruppo e stato dalla pagina canonica dell'opera."""
    markup = (root / "letteratura" / "opere" / f"{work_id}.html").read_text(encoding="utf-8-sig")
    values = dict(re.findall(r'<th scope="row">([^<]+)</th><td>(.*?)</td>', markup, re.S))
    return {
        "autore": re.sub(r"<[^>]+>", "", values.get("Autore / attribuzione preliminare", "")).strip(),
        "gruppo": re.sub(r"<[^>]+>", "", values.get("Gruppo", "")).strip(),
        "catalogazione": re.sub(r"<[^>]+>", "", values.get("Catalogazione", "")).strip(),
    }


def catalogue(root):
    base = build(root)
    geographic = {item["id"]: item for item in json.loads((root / "strumenti" / "registro_geografico_v040.json").read_text(encoding="utf-8"))["centri"]}
    rows = []
    for work in base["opere"]:
        details = work.get("approfondimento_storico", {})
        meta = page_metadata(root, work["id"])
        epochs = details.get("epoche_documentate_o_proposte") or work["finestre_ricerca"]
        territories = sorted({candidate["macroregione"] for candidate in work["macroregioni_candidate"]})
        centers = []
        for relation in work["relazioni_esistenti"]:
            center = geographic.get(relation["centro"])
            if center:
                centers.append({"nome": center["nome"], "pagina": center["pagina"], "epoca": center["epoca_id"]})
        rows.append({
            "id": work["id"], "titolo": work["titolo"], "autore": meta["autore"] or work["attribuzione_repertorio"],
            "tradizione": work["tradizione"], "tradizione_id": work["tradizione_id"], "gruppo": meta["gruppo"],
            "stato": details.get("stato", work["stato"]), "catalogazione": meta["catalogazione"],
            "epoche": epochs, "territori": territories, "centri": centers,
            "cronologia": details.get("cronologia"), "tipologia": details.get("tipologia"),
            "tipo_evidenza": details.get("tipo_evidenza"), "fonti": details.get("fonti", []),
            "pagina": f"opere/{work['id']}.html",
        })
    return sorted(rows, key=lambda row: (row["titolo"].casefold(), row["id"]))


def options(rows, key):
    values = set()
    for row in rows:
        value = row[key]
        values.update(value if isinstance(value, list) else [value])
    return sorted(filter(None, values), key=str.casefold)


def esc(value):
    return html.escape(text(value), quote=True)


def render_row(row):
    search = " ".join([row["id"], row["titolo"], row["autore"], row["tradizione"], row["gruppo"]]).casefold()
    centers = "".join(f'<a href="../{esc(center["pagina"])}">{esc(center["nome"])}</a>' for center in row["centri"]) or "—"
    sources = "".join(f'<li><a href="{esc(source["url"])}" target="_blank" rel="noopener">{esc(source["ente"])}</a></li>' for source in row["fonti"]) or "<li>Nessuna fonte individuale registrata</li>"
    chronology = esc(row["cronologia"]) or "Cronologia da verificare"
    kind = esc(row["tipologia"]) or "Tipologia da verificare"
    return f'''<article class="opera" data-search="{esc(search)}" data-tradizione="{esc(row["tradizione"])}" data-epoche="{esc("|".join(row["epoche"]))}" data-territori="{esc("|".join(row["territori"]))}" data-stato="{esc(row["stato"])}">
<h3><a href="{esc(row["pagina"])}">{esc(row["titolo"])}</a></h3>
<p class="opera-id">{esc(row["id"])} · {esc(row["autore"])}</p>
<dl><div><dt>Tradizione</dt><dd>{esc(row["tradizione"])}</dd></div><div><dt>Epoche</dt><dd>{esc(", ".join(row["epoche"])) or "—"}</dd></div><div><dt>Territori</dt><dd>{esc(", ".join(row["territori"])) or "—"}</dd></div><div><dt>Stato</dt><dd>{esc(row["stato"])}</dd></div><div><dt>Centri collegati</dt><dd>{centers}</dd></div></dl>
<details><summary>Cronologia, fonti e stato documentale</summary><p><strong>Tipologia:</strong> {kind}</p><p><strong>Cronologia:</strong> {chronology}</p><p><strong>Catalogazione:</strong> {esc(row["catalogazione"]) or "—"}</p><p><strong>Tipo di evidenza:</strong> {esc(row["tipo_evidenza"]) or "—"}</p><h4>Fonti registrate</h4><ul>{sources}</ul></details></article>'''


def select(name, label, values):
    choices = "".join(f'<option value="{esc(value)}">{esc(value)}</option>' for value in values)
    return f'<label>{label}<select name="{name}"><option value="">Tutte</option>{choices}</select></label>'


def page(rows):
    total = len(rows)
    filters = "".join([
        '<label>Ricerca<input name="q" type="search" placeholder="Titolo, autore o ID"></label>',
        select("tradizione", "Tradizione", options(rows, "tradizione")),
        select("epoca", "Epoca", options(rows, "epoche")),
        select("territorio", "Territorio", options(rows, "territori")),
        select("stato", "Stato documentale", options(rows, "stato")),
    ])
    cards = "\n".join(render_row(row) for row in rows)
    return f'''<!doctype html>
<!-- ATLANTE-LETTERARIO-V0.9.0 · generato automaticamente: non modificare a mano -->
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Indice opere — Atlante letterario</title><link rel="stylesheet" href="../assets/style.css"><style>
.filtri{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:1rem}}.filtri label{{display:grid;gap:.35rem;font-weight:600}}.filtri input,.filtri select{{font:inherit;padding:.55rem;border:1px solid #aaa;border-radius:.3rem}}.opera-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:1rem}}.opera{{border:1px solid #d3d3d3;border-radius:.5rem;padding:1rem}}.opera h3{{margin-top:0}}.opera-id{{font-size:.9em;color:#555}}.opera dl{{display:grid;grid-template-columns:1fr;gap:.45rem}}.opera dt{{font-weight:700}}.opera dd{{margin:0}}.opera details{{margin-top:.8rem}}.opera details ul{{padding-left:1.2rem}}.risultati{{font-weight:700}}
</style></head><body><header><h1>Indice delle opere letterarie</h1><p>Atlante — repertorio preliminare ante 1800</p></header><nav class="main-nav"><a href="../index.html">Home Atlante</a><a href="index.html">Letteratura e mitologia</a><a aria-current="page" href="indice-opere.html">Indice opere</a></nav><main><p><a href="index.html">Indice letterario</a></p><section class="card"><h2>Consultazione delle {total} opere</h2><p>Ricerca e filtri utilizzano esclusivamente i dati già registrati nel repertorio. I collegamenti ai centri sono contesti culturali preliminari, non prove automatiche di luogo di composizione o rappresentazione.</p><form class="filtri" id="filtri" onsubmit="return false">{filters}</form><p class="risultati" id="risultati" aria-live="polite">{total} opere visualizzate</p></section><section class="opera-grid" id="opere">{cards}</section></main><script>
(()=>{{const form=document.querySelector('#filtri'),cards=[...document.querySelectorAll('.opera')],out=document.querySelector('#risultati');const match=(card,key,value)=>!value||(' '+card.dataset[key]+' ').toLowerCase().includes(value.toLowerCase());function apply(){{const d=new FormData(form),q=(d.get('q')||'').toLowerCase().trim();let n=0;cards.forEach(card=>{{const ok=(!q||card.dataset.search.includes(q))&&match(card,'tradizione',d.get('tradizione'))&&match(card,'epoche',d.get('epoca'))&&match(card,'territori',d.get('territorio'))&&match(card,'stato',d.get('stato'));card.hidden=!ok;if(ok)n++}});out.textContent=`${{n}} opere visualizzate su {total}`}}form.addEventListener('input',apply);form.addEventListener('change',apply)}})();
</script></body></html>'''


# La pagina pubblica non incorpora 520 schede duplicate: legge le pagine e i
# registri canonici pubblicati nel repository. In questo modo l'indice resta
# piccolo, viene ricostruito automaticamente e non richiede una chiamata API
# per ogni opera durante la generazione.
def page(rows):
    total = len(rows)
    return f'''<!doctype html>
<!-- ATLANTE-LETTERARIO-V0.9.0 · generato automaticamente: non modificare a mano -->
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Indice opere — Atlante letterario</title><link rel="stylesheet" href="../assets/style.css"><style>
.filtri{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:1rem}}.filtri label{{display:grid;gap:.35rem;font-weight:600}}.filtri input,.filtri select{{font:inherit;padding:.55rem;border:1px solid #aaa;border-radius:.3rem}}.opera-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:1rem}}.opera{{border:1px solid #d3d3d3;border-radius:.5rem;padding:1rem}}.opera h3{{margin-top:0}}.opera-id{{font-size:.9em;color:#555}}.opera dl{{display:grid;gap:.45rem}}.opera dt{{font-weight:700}}.opera dd{{margin:0}}.opera details{{margin-top:.8rem}}.opera details ul{{padding-left:1.2rem}}.risultati{{font-weight:700}}
</style></head><body><header><h1>Indice delle opere letterarie</h1><p>Atlante — repertorio preliminare ante 1800</p></header><nav class="main-nav"><a href="../index.html">Home Atlante</a><a href="index.html">Letteratura e mitologia</a><a aria-current="page" href="indice-opere.html">Indice opere</a></nav><main><p><a href="index.html">Indice letterario</a></p><section class="card"><h2>Consultazione delle {total} opere</h2><p>Ricerca e filtri utilizzano esclusivamente i dati già registrati nel repertorio. I collegamenti ai centri sono contesti culturali preliminari, non prove automatiche di luogo di composizione o rappresentazione.</p><form class="filtri" id="filtri" onsubmit="return false"><label>Ricerca<input name="q" type="search" placeholder="Titolo, autore o ID"></label><label>Tradizione<select name="tradizione"><option value="">Tutte</option></select></label><label>Epoca<select name="epoca"><option value="">Tutte</option></select></label><label>Territorio<select name="territorio"><option value="">Tutti</option></select></label><label>Stato documentale<select name="stato"><option value="">Tutti</option></select></label></form><p class="risultati" id="risultati" aria-live="polite">Caricamento dell'indice…</p></section><section class="opera-grid" id="opere"></section></main><script>
(()=>{{
 const form=document.querySelector('#filtri'),out=document.querySelector('#risultati'),box=document.querySelector('#opere'),esc=s=>String(s??'').replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
 const read=async url=>{{const r=await fetch(url);if(!r.ok)throw new Error(url);return r.text()}}, field=(doc,label)=>{{const th=[...doc.querySelectorAll('th')].find(x=>x.textContent.trim()===label);return th?.parentElement.querySelector('td')?.textContent.trim()||''}}, option=(name,value)=>{{if(!value)return;const s=form.elements[name];if(![...s.options].some(o=>o.value===value))s.add(new Option(value,value))}};
 async function mapLimit(items,limit,fn){{const output=[];let next=0;await Promise.all(Array.from({{length:Math.min(limit,items.length)}},async()=>{{while(next<items.length){{const i=next++;output[i]=await fn(items[i])}}}}));return output}}
 async function load(){{
  const [home,research,geography]=await Promise.all([read('index.html'),fetch('../strumenti/approfondimenti_letterari_v051.json').then(r=>r.json()),fetch('../strumenti/registro_geografico_v040.json').then(r=>r.json())]);
  const homeDoc=new DOMParser().parseFromString(home,'text/html'),traditions=[...new Set([...homeDoc.querySelectorAll('a[href^="tradizioni/"]')].map(a=>a.getAttribute('href')))];
  const lists=await Promise.all(traditions.map(async href=>{{const doc=new DOMParser().parseFromString(await read(href),'text/html'),tradizione=doc.querySelector('h1')?.textContent.trim()||href;return [...doc.querySelectorAll('a[href^="../opere/"]')].map(a=>{{const id=(a.getAttribute('href').match(/LET-[0-9a-f]{{14}}/)||[])[0];return {{id,titolo:a.querySelector('strong')?.textContent.trim()||id,autore:a.querySelector('.index-content span')?.textContent.trim()||'Da verificare / classificare',tradizione,pagina:a.getAttribute('href').replace('../','')}}}})}}));
  const base=lists.flat().filter(x=>x.id), byId=new Map(Object.entries(research.opere||{{}})), centers=geography.centri||[];
  const rows=await mapLimit(base,12,async row=>{{const doc=new DOMParser().parseFromString(await read(row.pagina),'text/html'),detail=byId.get(row.id)||{{}},epoche=detail.epoche_documentate_o_proposte?.length?detail.epoche_documentate_o_proposte:[field(doc,'Epoca')].filter(x=>x&&!x.startsWith('Da verificare')),territorio=field(doc,'Macroregione'),centro=field(doc,'Centro abitato'),linked=centers.find(c=>c.nome===centro&&(!epoche.length||epoche.includes(c.epoca_id)))||centers.find(c=>c.nome===centro);return {{...row,epoche,territorio:territorio.startsWith('Da verificare')?'':territorio,centro,centroPagina:linked?.pagina||'',stato:detail.stato||field(doc,'Catalogazione')||'da_verificare',cronologia:detail.cronologia||'',tipologia:detail.tipologia||'',evidenza:detail.tipo_evidenza||'',fonti:detail.fonti||[]}}}});
  rows.forEach(r=>{{option('tradizione',r.tradizione);r.epoche.forEach(x=>option('epoca',x));option('territorio',r.territorio);option('stato',r.stato)}});['tradizione','epoca','territorio','stato'].forEach(n=>{{const s=form.elements[n],values=[...s.options].slice(1).sort((a,b)=>a.text.localeCompare(b.text,'it'));values.forEach(o=>s.append(o))}});
  function render(){{const d=new FormData(form),q=(d.get('q')||'').toLowerCase().trim(),yes=r=>(!q||[r.id,r.titolo,r.autore].join(' ').toLowerCase().includes(q))&&(!d.get('tradizione')||r.tradizione===d.get('tradizione'))&&(!d.get('epoca')||r.epoche.includes(d.get('epoca')))&&(!d.get('territorio')||r.territorio===d.get('territorio'))&&(!d.get('stato')||r.stato===d.get('stato'));const visible=rows.filter(yes);out.textContent=`${{visible.length}} opere visualizzate su ${{rows.length}}`;box.innerHTML=visible.map(r=>{{const sources=r.fonti.length?`<ul>${{r.fonti.map(f=>`<li><a href="${{esc(f.url)}}" target="_blank" rel="noopener">${{esc(f.ente)}}</a></li>`).join('')}}</ul>`:'<p>Nessuna fonte individuale registrata.</p>',center=r.centroPagina?`<a href="../${{esc(r.centroPagina)}}">${{esc(r.centro)}}</a>`:esc(r.centro)||'—';return `<article class="opera"><h3><a href="${{esc(r.pagina)}}">${{esc(r.titolo)}}</a></h3><p class="opera-id">${{esc(r.id)}} · ${{esc(r.autore)}}</p><dl><div><dt>Tradizione</dt><dd>${{esc(r.tradizione)}}</dd></div><div><dt>Epoche</dt><dd>${{esc(r.epoche.join(', '))||'—'}}</dd></div><div><dt>Territorio</dt><dd>${{esc(r.territorio)||'—'}}</dd></div><div><dt>Stato</dt><dd>${{esc(r.stato)}}</dd></div><div><dt>Centro collegato</dt><dd>${{center}}</dd></div></dl><details><summary>Cronologia, fonti e stato documentale</summary><p><strong>Tipologia:</strong> ${{esc(r.tipologia)||'Da verificare'}}</p><p><strong>Cronologia:</strong> ${{esc(r.cronologia)||'Da verificare'}}</p><p><strong>Tipo di evidenza:</strong> ${{esc(r.evidenza)||'—'}}</p><h4>Fonti registrate</h4>${{sources}}</details></article>`}}).join('')}}
  form.addEventListener('input',render);form.addEventListener('change',render);render();
 }}
 load().catch(error=>{{out.textContent='Impossibile caricare l’indice. Riprova più tardi.';console.error(error)}});
}})();
</script></body></html>'''


def generate(root, output):
    rows = catalogue(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page(rows), encoding="utf-8")
    return {"opere": len(rows), "tradizioni": len(options(rows, "tradizione")), "epoche": len(options(rows, "epoche")), "territori": len(options(rows, "territori")), "fonti": sum(len(row["fonti"]) for row in rows)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output or root / "letteratura" / "indice-opere.html"
    print(json.dumps(generate(root, output), ensure_ascii=False))


if __name__ == "__main__":
    main()

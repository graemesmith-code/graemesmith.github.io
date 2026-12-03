"""Rebuild Rabbit's static, public source mirror from the approved live export.

Run: python rabbit/build_sources.py 2026-12-02
Review the diff, then commit the generated rabbit/sources directory.
"""
import json
import sys
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

API = "https://rabbit-source-catalog.automatic-de-6954.chatgpt.site/api/catalog"
ROOT = "/rabbit/sources/"
AGENT_INDEX = "https://raw.githubusercontent.com/graemesmith-code/graemesmith.github.io/main/rabbit/sources/index.html"
SIZE = 70
CSS = """body{max-width:64rem;margin:auto;padding:1rem 1.25rem 3rem;
background:#f7f5ed;color:#2d332b;font:17px/1.5 Georgia,serif}
a{color:#2e5430;text-underline-offset:.2em;overflow-wrap:anywhere}
nav{display:flex;flex-wrap:wrap;gap:.45rem 1rem}
h1,h2{line-height:1.2}
li{margin-block:.35rem}"""
def t(v):
    return escape(" ".join(str(v or "").split()))
def safe_url(v):
    if not isinstance(v, str): return ""
    try:
        p = urlsplit(v)
    except ValueError:
        return ""
    return escape(v, quote=True) if p.scheme in ("https", "http") and p.netloc and not p.username and not p.password else ""
def page(title, slug, body, previous=None, following=None):
    rel = "".join(f'<link rel="{name}" href="{path}">' for name,path in (
        ("prev",previous),("next",following)) if path)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="description" content="Rabbit public-record sources for journalists and researchers. No JavaScript required.">
<link rel="canonical" href="https://graemesmith.com{ROOT}{slug}">{rel}
<style>{CSS}</style></head>
<body><main>
<nav aria-label="Rabbit navigation"><a href="/rabbit/">Rabbit home</a><a href="{ROOT}">All source pages</a><a href="{AGENT_INDEX}">AI-agent index on GitHub</a></nav>
<h1>{title}</h1>
{body}
</main></body></html>
"""
def build(data, day, out):
    sources = sorted(data["systems"], key=lambda r: (r["name"].casefold(),r["id"]))
    ids = {x["id"] for x in sources}
    if not sources or len(ids) != len(sources) or len(sources) < 1500:
        raise ValueError("Unexpected public source export; refusing to replace the mirror")
    out.mkdir(parents=True,exist_ok=True)
    chunks = [sources[i:i+SIZE] for i in range(0,len(sources),SIZE)]
    names = [f"page-{n:02}.html" for n in range(1,len(chunks)+1)]
    index = []
    for i,group in enumerate(chunks):
        start,end = i*SIZE+1,i*SIZE+len(group)
        bounds = f'{t(group[0]["name"])} to {t(group[-1]["name"])}'
        index.append(f'<li><a href="{names[i]}">Sources {start}–{end}: {bounds}</a></li>')
        rows = []
        for r in group:
            title = t(r["name"])
            link = safe_url(r.get("url"))
            lead = f'<a href="{link}">{title}</a>' if link else title
            tags = " · ".join(t(r.get(key)) for key in ("country","topic","access") if r.get(key))
            rows.append(f'<li id="{t(r["id"])}"><strong>{t(r["id"])}</strong> {lead} <span>({tags})</span></li>')
        before=names[i-1] if i>0 else None
        after=names[i+1] if i+1<len(names) else None
        nav="".join(f'<a href="{p}">{title}</a>' for title,p in (("Previous page",before),("Next page",after)) if p)
        body=f'<p>Snapshot: <time datetime="{day}">{day}</time>. Sources {start}–{end} of {len(sources):,}, sorted by name.</p>\n<ul>\n'+"\n".join(rows)+f'\n</ul><nav aria-label="Source pages">{nav}</nav>'
        (out/names[i]).write_text(page(f"Rabbit: sources {start}–{end}",names[i],body,before,after),encoding="utf-8")
    intro=f"""<p>JavaScript-free directory of {len(sources):,} public sources as of <time datetime="{day}">{day}</time>. Each entry gives the Rabbit source ID, name, publisher link if listed, jurisdiction, subject and access type.</p>
<p>For AI agents: <a href="{AGENT_INDEX}">open this index on GitHub</a>, then follow the page links there. The source pages are sorted by name. Rabbit lists where to look; it does not host the underlying records.</p>
<h2>Source pages</h2><ol>\n"""+"\n".join(index)+"\n</ol>"
    (out/"index.html").write_text(page("Rabbit: static catalog of public-record sources","",intro),encoding="utf-8")
    for old in out.glob("page-*.html"):
        if old.name not in names:
            old.unlink()

if __name__ == "__main__":
    day = date.fromisoformat(sys.argv[1]).isoformat()
    if len(sys.argv)>2:
        data=json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    else:
        with urlopen(API, timeout=60) as response:
            data=json.load(response)
    build(data,day,Path(__file__).parent/"sources")

#!/usr/bin/env python3
"""Build compact knowledge index for Puszek chat from llms maps + lesson HTML."""
from __future__ import annotations
import json, re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "api" / "_knowledge.json"
SOURCES = {"ru": ROOT/"site/llms-full.txt", "pl": ROOT/"site/pl/llms-full.txt", "en": ROOT/"site/en/llms-full.txt"}
ENTRY = re.compile(r"^- (.+?) — (https://\S+)\s*$")
SKIP = re.compile(r"<(script|style|nav|header|footer)\b.*?</\1>", re.S|re.I)

class Text(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]; self.skip=0
    def handle_starttag(self,t,a):
        if t in {"script","style","nav","header","footer"}: self.skip+=1
    def handle_endtag(self,t):
        if t in {"script","style","nav","header","footer"} and self.skip: self.skip-=1
    def handle_data(self,d):
        if not self.skip and d.strip(): self.parts.append(d.strip())

def local_path(url):
    p=urlparse(url).path.lstrip("/")
    return ROOT/"site"/p

def excerpt(url):
    path=local_path(url)
    if path.suffix!=".html" or not path.exists(): return ""
    src=path.read_text(encoding="utf-8",errors="ignore")
    m=re.search(r"<article\b.*?</article>",src,re.S|re.I)
    parser=Text(); parser.feed(m.group(0) if m else src)
    text=re.sub(r"\s+"," "," ".join(parser.parts))
    return text[:900]

def build():
    items=[]; seen=set()
    for lang,path in SOURCES.items():
        if not path.exists(): continue
        lines=path.read_text(encoding="utf-8").splitlines()
        for i,line in enumerate(lines):
            m=ENTRY.match(line)
            if not m: continue
            title,url=m.groups(); url=url.replace("www.cartesianschool.org","cartesianschool.org")
            if (lang,url) in seen: continue
            seen.add((lang,url))
            summary=""
            if i+1<len(lines) and lines[i+1].startswith("  "): summary=lines[i+1].strip()
            items.append({"lang":lang,"title":title.strip(),"url":url,"summary":summary[:300],"text":excerpt(url)})
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"items":items},ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print(f"Puszek knowledge: {len(items)} entries -> {OUT} ({OUT.stat().st_size} bytes)")
    return items

if __name__=="__main__": build()

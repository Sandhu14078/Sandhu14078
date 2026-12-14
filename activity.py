"""Render the public GitHub contribution calendar. No private API access."""
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from pathlib import Path
from datetime import date
import os
import json
import re

user = "Sandhu14078"
def read(url):
    req = Request(url, headers={"User-Agent":"portfolio-calendar", "Accept-Language":"en-US"})
    if url.startswith("https://api.github.com/") and os.getenv("GH_TOKEN"):
        req.add_header("Authorization", "Bearer "+os.environ["GH_TOKEN"])
    with urlopen(req, timeout=30) as r:
        return r.read().decode()

class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "data-date" in a and "data-level" in a:
            d = date.fromisoformat(a["data-date"])
            self.days[int(a["data-ix"]), (d.weekday()+1)%7] = (d,int(a["data-level"]))

page = read(f"https://github.com/users/{user}/contributions")
parser = Calendar()
parser.feed(page)
days = parser.days
if len(days) < 350:
    raise RuntimeError("Incomplete calendar. Keep previous artwork.")
total = int(re.search(r'([\d,]+)\s+contributions?\s+in the last year',page).group(1).replace(",",""))
repos = []
for i in range(1,21):
    rows = json.loads(read(f"https://api.github.com/users/{user}/repos?per_page=100&page={i}&type=owner"))
    repos.extend(r for r in rows if not r["fork"] and not r["private"])
    if len(rows) < 100:
        break
active = {xy for xy,(_,level) in days.items() if level}
metrics = [(total,"Contributions"),(len(active),"Active days"),(len(repos),"Public repos"),(sum(r["stargazers_count"] for r in repos),"Stars on my repos")]
print(metrics)
cols = 1+max(x for x,y in days)
# Sweep from west to east. Visit every occupied row of a column before moving on.
path = [(-1,3)]
for x in range(cols+2):
    y = path[-1][1]
    path.append((x,y))
    targets = [b for a,b in active if a==x]
    if targets:
        for target in sorted(set((min(targets),max(targets))),key=lambda v:abs(v-y)):
            while y!=target:
                y += 1 if y<target else -1
                path.append((x,y))
path.extend([path[-1]]*14)
assert active <= set(path)
duration = round(len(path)*.14,2)
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="272" viewBox="0 0 920 272" font-family="Segoe UI, Arial, sans-serif">',
       '<title>Public GitHub activity for Muhammad Ahad Ali</title><style>@media(prefers-reduced-motion:reduce){.snake{display:none}.day{opacity:1!important}}</style><rect width="920" height="272" rx="18" fill="#090c13"/>',
       '<text x="36" y="35" fill="#a6d8ff" font-size="13" letter-spacing="2">PUBLIC ACTIVITY</text>',
       f'<text x="883" y="35" text-anchor="end" fill="#b7c9e1" font-size="14">Year to {max(d for d,l in days.values()):%d %b %Y}</text>']
for i,(value,label) in enumerate(metrics):
    x=36+i*222
    out.append(f'<text x="{x}" y="85" font-size="32" font-weight="600" fill="#f2f6ff">{value:,}</text><text x="{x}" y="109" font-size="16" fill="#b9c9e0">{label}</text>')
    if i:
        out.append(f'<path d="M{x-30} 59v52" stroke="#243143"/>')
def point(x,y):
    return f"{36+16*x} {139+16*y}"
def cell(c):
    return f'<rect width="13" height="13" rx="3" fill="{c}"/>'
for x,y in sorted(days):
    d,l = days[x,y]
    out.append(f'<g transform="translate({point(x,y)})">'+cell("#1a2233"))
    if l:
        at = path.index((x,y))/(len(path)-1)
        color = ["","#36579a","#598cf5","#82c4ff","#a2f3ff"][l]
        out.append(f'<g class="day">{cell(color)}<animate attributeName="opacity" values="1;0;1;1" keyTimes="0;{at:.5f};0.99;1" calcMode="discrete" dur="{duration}s" repeatCount="indefinite"/></g>')
    out.append('</g>')
for i in range(6,-1,-1):
    positions = ";".join(point(*path[max(0,j-i)]) for j in range(len(path)))
    out.append(f'<g class="snake" opacity="{1-i*.11:.2f}"><animateTransform attributeName="transform" type="translate" values="{positions}" dur="{duration}s" repeatCount="indefinite"/>')
    out.append(cell("#ae99ff" if i else "#f7f4ff"))
    if not i:
        out.append('<path d="M9 3v2m0 3v2" stroke="#111932" stroke-width="2"/>')
    out.append('</g>')
out.append('</svg>')
Path("assets/activity.svg").write_text("\n".join(out), encoding="utf-8", newline="\n")

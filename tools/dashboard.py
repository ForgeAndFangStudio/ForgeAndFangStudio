#!/usr/bin/env python3
"""Render only the aggregate counts GitHub exposes publicly; no credentials or dependencies."""
import argparse
import datetime as dt
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.request import Request, urlopen

ACCOUNT = "ForgeAndFangStudio"
URL = f"https://github.com/users/{ACCOUNT}/contributions"
ROOT = Path(__file__).resolve().parents[1]
THEMES = {
    "dark": dict(bg="#0c111b", panel="#131c2b", border="#26374a", text="#e8f0f6",
                 mute="#a5b5c6", accent="#64f7b1", cyan="#57cffc",
                 levels=["#202c3d","#154d40","#217a55","#32b47f","#64f7b1"]),
    "light": dict(bg="#f6f9fc", panel="#ffffff", border="#cedce8", text="#142637",
                  mute="#485e70", accent="#087647", cyan="#075785",
                  levels=["#e3ebf1","#c3eed7","#74d3a2","#269b68","#087647"]),
}

class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.dates, self.tips = {}, {}
        self.tip_id, self.tip_text = None, []
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="td" and a.get("data-date") and a.get("id"):
            self.dates[a["id"]]=dt.date.fromisoformat(a["data-date"])
        if tag=="tool-tip" and a.get("for"):
            self.tip_id, self.tip_text=a["for"], []
    def handle_data(self, data):
        if self.tip_id is not None:
            self.tip_text.append(data)
    def handle_endtag(self, tag):
        if tag=="tool-tip" and self.tip_id is not None:
            self.tips[self.tip_id]=" ".join(self.tip_text).strip()
            self.tip_id=None

def parse_calendar(markup):
    parser=CalendarParser(); parser.feed(markup)
    if not parser.dates:
        raise ValueError("No public contribution data was found")
    result={}
    for cell, day in parser.dates.items():
        text=parser.tips.get(cell,"")
        m=re.match(r"^(No|[0-9][0-9,]*) contributions? on ",text)
        if not m:
            raise ValueError(f"Unrecognized contribution tooltip on {day}")
        if day in result:
            raise ValueError(f"Duplicate contribution date: {day}")
        result[day]=0 if m.group(1)=="No" else int(m.group(1).replace(",",""))
    return dict(sorted(result.items()))

def validate_year(daily, today):
    days=list(daily)
    if not 365 <= len(days) <= 371:
        raise ValueError(f"Expected complete annual calendar, got {len(days)} dates")
    if days[-1] < today-dt.timedelta(days=2) or days[-1] > today+dt.timedelta(days=1):
        raise ValueError("Calendar is stale or future-dated")
    if any(b-a != dt.timedelta(days=1) for a,b in zip(days,days[1:])):
        raise ValueError("Calendar has missing dates")

def summarize(daily):
    end=max(daily)
    streak=longest=run=0
    for day,n in sorted(daily.items()):
        run=run+1 if n else 0
        longest=max(run,longest)
    cursor=end if daily[end] else end-dt.timedelta(days=1)
    while daily.get(cursor,0)>0:
        streak+=1;cursor-=dt.timedelta(days=1)
    return {"total":sum(daily.values()),"active":sum(v>0 for v in daily.values()),
            "recent":sum(v for d,v in daily.items() if d>end-dt.timedelta(days=30)),
            "streak":streak,"longest":longest}

def render(daily,theme):
    c=THEMES[theme]; s=summarize(daily)
    days=list(sorted(daily)); first=days[0]; last=days[-1]
    sunday=first-dt.timedelta(days=(first.weekday()+1)%7)
    peak=max(daily.values())
    def rect(x,y,w,h,fill,rx=0,stroke=None):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"'+(f' stroke="{stroke}"' if stroke else '')+'/>'
    def txt(x,y,value,size=14,color=None,weight=400):
        return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color or c["text"]}" font-weight="{weight}">{escape(str(value))}</text>'
    shapes=[
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="390" viewBox="0 0 920 390" role="img" aria-labelledby="title desc" font-family="system-ui, -apple-system, Segoe UI, sans-serif">',
        '<title id="title">Forge &amp; Fang Studios — GitHub contribution activity</title>',
        f'<desc id="desc">{s["total"]} contributions, {s["active"]} active days, {s["recent"]} in the latest 30 days, based on public GitHub calendar totals including private counts GitHub exposes.</desc>',
        rect(1,1,918,388,c["bg"],18,c["border"]),rect(25,25,4,42,c["accent"],2),
        txt(43,36,"FORGE & FANG  /  FIELD NOTES",12,c["cyan"],700),
        txt(43,64,"Engineering activity",26,c["text"],700),
        txt(675,39,last.strftime("CALENDAR THROUGH %d %b %Y").upper(),11,c["mute"],600)]
    cards=[("Contributions",s["total"],"Rolling calendar"),("Active days",s["active"],"Days with activity"),
           ("Last 30 days",s["recent"],"Recent contributions"),("Current streak",f'{s["streak"]} days',f'Best: {s["longest"]} days')]
    for i,(label,value,note) in enumerate(cards):
        x=24+i*221
        shapes.extend([rect(x,84,209,84,c["panel"],11,c["border"]),txt(x+14,105,label,12,c["mute"],600),
                       txt(x+14,136,value,27,c["accent"],700),txt(x+14,155,note,11,c["mute"])])
    shapes.extend([txt(27,194,"CONTRIBUTION MATRIX",12,c["text"],700),
                   txt(27,340,"Counts are contributions, not necessarily commits.",12,c["mute"]),
                   txt(27,361,"Public GitHub calendar · includes private activity counts only when shared.",12,c["mute"])])
    stride=14; left=97; top=222
    for label,row in (("Mon",1),("Wed",3),("Fri",5)):
        shapes.append(txt(50,top+row*stride+10,label,10,c["mute"]))
    months=set()
    for day,value in sorted(daily.items()):
        delta=(day-sunday).days; col,row=divmod(delta,7)
        x,y=left+col*stride,top+row*stride
        key=(day.year,day.month)
        if key not in months and day.day==1:
            shapes.append(txt(x,214,day.strftime("%b"),10,c["mute"]))
            months.add(key)
        level=0 if value==0 else min(4,1+int(4*(value-1)/max(1,peak)))
        label=f"{day.isoformat()}: {value} contributions"
        shapes.append(f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{c["levels"][level]}"><title>{escape(label)}</title></rect>')
    shapes.append(txt(686,342,"Less",11,c["mute"]))
    for i,color in enumerate(c["levels"]): shapes.append(rect(720+i*15,330,11,11,color,2))
    shapes.append(txt(802,342,"More",11,c["mute"]))
    shapes.append("</svg>")
    return "\n".join(shapes)+"\n"

def main():
    p=argparse.ArgumentParser(); p.add_argument("--html",type=Path); args=p.parse_args()
    if args.html:
        markup=args.html.read_text(encoding="utf-8")
    else:
        req=Request(URL,headers={"User-Agent":"ForgeAndFangStudio-profile-dashboard/1","Accept":"text/html"})
        with urlopen(req,timeout=40) as response:
            if response.geturl()!=URL: raise ValueError("Unexpected calendar redirect")
            markup=response.read(2_000_000).decode("utf-8")
    daily=parse_calendar(markup)
    validate_year(daily,dt.datetime.now(dt.timezone.utc).date())
    from classic_widgets import widgets, public_languages
    visuals=widgets(daily,public_languages(ACCOUNT))
    for theme in THEMES:
        visuals[f"activity-{theme}.svg"]=render(daily,theme)
    directory=ROOT/"assets"/"classic"
    directory.mkdir(exist_ok=True)
    for name,svg in visuals.items():
        target=(ROOT/"assets" if name.startswith("activity-") else directory)/name
        target.write_text(svg,encoding="utf-8")
    print(f"Validated {len(daily)} dates; {summarize(daily)}; through {max(daily)}")

if __name__=="__main__": main()

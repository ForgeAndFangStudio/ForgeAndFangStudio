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

def validate_calendar_year(daily, year):
    first=dt.date(year,1,1); last=dt.date(year,12,31)
    expected={first+dt.timedelta(days=i) for i in range((last-first).days+1)}
    if set(daily)!=expected:
        raise ValueError(f"Calendar for {year} is incomplete or has an unexpected date range")
    if any(not isinstance(n,int) or n<0 for n in daily.values()):
        raise ValueError("Invalid contribution count")

def collect_history(opened,today,fetch):
    if opened>today or today.year-opened.year>20:
        raise ValueError("Unexpected account history date range")
    history={}
    for year in range(opened.year,today.year+1):
        daily=fetch(year)
        validate_calendar_year(daily,year)
        history.update((d,n) for d,n in daily.items() if opened<=d<=today)
    if len(history)!=(today-opened).days+1:
        raise ValueError("Incomplete account contribution history")
    return dict(sorted(history.items()))

def fetch_calendar_year(year):
    url=f"{URL}?from={year}-01-01&to={year}-12-31"
    req=Request(url,headers={"User-Agent":"ForgeAndFangStudio-profile-dashboard/1","Accept":"text/html"})
    with urlopen(req,timeout=40) as response:
        if response.geturl()!=url: raise ValueError("Unexpected calendar redirect")
        return parse_calendar(response.read(2_000_000).decode("utf-8"))

def group_by_year(daily):
    result={}
    for d,n in sorted(daily.items()):
        result.setdefault(d.year,{})[d]=n
    return result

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
    years=group_by_year(daily); extra=140*(len(years)-1); height=390+extra
    peak=max(daily.values())
    def rect(x,y,w,h,fill,rx=0,stroke=None):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"'+(f' stroke="{stroke}"' if stroke else '')+'/>'
    def txt(x,y,value,size=14,color=None,weight=400):
        return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color or c["text"]}" font-weight="{weight}">{escape(str(value))}</text>'
    shapes=[
        f'<svg xmlns="http://www.w3.org/2000/svg" width="920" height="{height}" viewBox="0 0 920 {height}" role="img" aria-labelledby="title desc" font-family="system-ui, -apple-system, Segoe UI, sans-serif">',
        '<title id="title">Forge &amp; Fang Studios — GitHub contribution activity</title>',
        f'<desc id="desc">{s["total"]} contributions, {s["active"]} active days, {s["recent"]} in the latest 30 days, since {first.isoformat()}, based on public GitHub calendar totals including private counts GitHub exposes.</desc>',
        rect(1,1,918,height-2,c["bg"],18,c["border"]),rect(25,25,4,42,c["accent"],2),
        txt(43,36,"FORGE & FANG  /  FIELD NOTES",12,c["cyan"],700),
        txt(43,64,"Engineering activity",26,c["text"],700),
        txt(675,39,last.strftime("CALENDAR THROUGH %d %b %Y").upper(),11,c["mute"],600)]
    cards=[("Contributions",s["total"],"Since account creation"),("Active days",s["active"],"Days with activity"),
           ("Last 30 days",s["recent"],"Recent contributions"),("Current streak",f'{s["streak"]} days',f'Best: {s["longest"]} days')]
    for i,(label,value,note) in enumerate(cards):
        x=24+i*221
        shapes.extend([rect(x,84,209,84,c["panel"],11,c["border"]),txt(x+14,105,label,12,c["mute"],600),
                       txt(x+14,136,value,27,c["accent"],700),txt(x+14,155,note,11,c["mute"])])
    shapes.extend([txt(27,194,"ALL-TIME CONTRIBUTION MATRIX",12,c["text"],700),
                   txt(27,340+extra,f"Coverage: {first:%d %b %Y} – {last:%d %b %Y}",12,c["mute"]),
                   txt(27,361+extra,"Public GitHub calendar · includes private activity counts only when shared.",12,c["mute"])])
    stride=14; left=97
    for i,(year,year_days) in enumerate(years.items()):
        top=222+i*140; start=min(year_days)
        sunday=start-dt.timedelta(days=(start.weekday()+1)%7)
        shapes.append(txt(27,top-8,str(year),11,c["cyan"],700))
        for label,row in (("Mon",1),("Wed",3),("Fri",5)):
            shapes.append(txt(50,top+row*stride+10,label,10,c["mute"]))
        months=set()
        for day,value in year_days.items():
            delta=(day-sunday).days; col,row=divmod(delta,7)
            x,y=left+col*stride,top+row*stride
            key=(day.year,day.month)
            if key not in months and (day.day==1 or (day==start and day.day<=15)):
                shapes.append(txt(x,top-8,day.strftime("%b"),10,c["mute"]))
                months.add(key)
            level=0 if value==0 else min(4,1+int(4*(value-1)/max(1,peak)))
            label=f"{day.isoformat()}: {value} contributions"
            shapes.append(f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{c["levels"][level]}"><title>{escape(label)}</title></rect>')
    shapes.append(txt(686,342+extra,"Less",11,c["mute"]))
    for i,color in enumerate(c["levels"]): shapes.append(rect(720+i*15,330+extra,11,11,color,2))
    shapes.append(txt(802,342+extra,"More",11,c["mute"]))
    shapes.append("</svg>")
    return "\n".join(shapes)+"\n"

def main():
    argparse.ArgumentParser(description="Render all-time public GitHub profile contribution history").parse_args()
    from classic_widgets import widgets, public_languages, get_json
    account=get_json(f"https://api.github.com/users/{ACCOUNT}")
    if account.get("login")!=ACCOUNT: raise ValueError("Unexpected account identity")
    opened=dt.date.fromisoformat(account["created_at"][:10])
    today=dt.datetime.now(dt.timezone.utc).date()
    daily=collect_history(opened,today,fetch_calendar_year)
    visuals=widgets(daily,public_languages(ACCOUNT))
    for theme in THEMES:
        visuals[f"activity-{theme}.svg"]=render(daily,theme)
    directory=ROOT/"assets"/"classic"
    directory.mkdir(exist_ok=True)
    for name,svg in visuals.items():
        target=(ROOT/"assets" if name.startswith("activity-") else directory)/name
        target.write_text(svg,encoding="utf-8")
    print(f"Validated {len(daily)} dates; {summarize(daily)}; {min(daily)} through {max(daily)}; yearly totals: {[(year,sum(days.values())) for year,days in group_by_year(daily).items()]}")

if __name__=="__main__": main()

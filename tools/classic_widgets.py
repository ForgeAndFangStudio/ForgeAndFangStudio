"""Classic neon profile widgets. Public aggregates only; no private repo access."""
import datetime as dt
import json
import colorsys
from html import escape
import math
import os
import re
from urllib.request import Request, HTTPRedirectHandler, build_opener

DARK={"bg":"#0d0717","panel":"#170e23","edge":"#40264e","fg":"#e8e0ee","muted":"#bcabc5","green":"#39ff14","cyan":"#00f0ff","pink":"#ff507f"}
LIGHT={"bg":"#f8fbff","panel":"#eaf2f5","edge":"#c8d6e0","fg":"#122138","muted":"#536b7e","green":"#137b36","cyan":"#007aa2","pink":"#a82b66"}
def start(w,h,title,p):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" font-family="Verdana, Arial, sans-serif"><title>{escape(title)}</title>',
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="9" fill="{p["bg"]}" stroke="{p["edge"]}"/>']
def finish(s): return "\n".join(s+["</svg>"])+"\n"
def t(x,y,text,size=13,color=None,weight=400,anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color or DARK["fg"]}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(text))}</text>'
def rect(x,y,w,h,color,rx=2):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{color}"/>'
def polygon(points,fill):
    return '<polygon points="'+" ".join(f"{x:.1f},{y:.1f}" for x,y in points)+f'" fill="{fill}"/>'
def dim(hexcolor,f=.6):
    return "#"+"".join(f"{int(int(hexcolor[i:i+2],16)*f):02x}" for i in (1,3,5))
def shade(value,peak,dark):
    colors=("#221a36","#46327a","#a238bb","#ee487c","#39ff14") if dark else ("#dce9e8","#a9dba9","#77bc75","#38a357","#167c3b")
    i=0 if value==0 else min(4,1+int(4*(value-1)/max(1,peak)))
    return colors[i]
def ordered(daily):
    startday=min(daily); sunday=startday-dt.timedelta(days=(startday.weekday()+1)%7)
    return [(d,(d-sunday).days//7,(d-sunday).days%7,v) for d,v in sorted(daily.items())]

def wall_panel_height(daily):
    return max(465,150+max(col for _,col,_,_ in ordered(daily))*11+79+70)

def wall_panel(daily,theme,peak):
    from dashboard import summarize
    p=DARK if theme=="dark" else LIGHT
    stats=summarize(daily)
    height=wall_panel_height(daily)
    s=start(1280,height,"3D contribution wall",p)
    s+=[t(35,43,"FORGE & FANG STUDIOS",17,p["cyan"],700),t(35,74,f"3D CONTRIBUTION WALL · {min(daily).year}",28,p["fg"],700),
        t(1245,39,f"{min(daily):%d %b %Y} – {max(daily):%d %b %Y}",12,p["muted"],400,"end")]
    # As in the original wall, calendar position follows the seasonal color spectrum;
    # elevation alone encodes actual contribution count, zero days stay flat.
    for d,c,r,v in sorted(ordered(daily),key=lambda x:x[1]+x[2]):
        x,y=150+c*20-r*18,150+c*11+r*10
        h=2+(v/max(1,peak))**.60*105
        a,b,cc,dd=(x,y-h),(x+18,y+10-h),(x+1,y+19-h),(x-17,y+9-h)
        hue=(.02+c/52*.88)%1
        rgb=colorsys.hsv_to_rgb(hue,.88 if v else .62,
            (.55+.45*(v/max(1,peak)) if v else .24) if theme=="dark" else (.65+.35*(v/max(1,peak)) if v else .90))
        color="#"+"".join(f"{round(vv*255):02x}" for vv in rgb)
        s.append(f'<g><title>{d.isoformat()}: {v} contributions</title>')
        s.append(polygon([b,cc,(cc[0],cc[1]+h),(b[0],b[1]+h)],dim(color,.52)))
        s.append(polygon([dd,cc,(cc[0],cc[1]+h),(dd[0],dd[1]+h)],dim(color,.72)))
        s.append(polygon([a,b,cc,dd],color));s.append('</g>')
    s+=[f'<rect x="858" y="100" width="350" height="224" rx="12" fill="{p["panel"]}" stroke="{p["edge"]}"/>',
        t(880,134,"ENGINEERING SIGNAL",16,p["cyan"],700)]
    for i,(label,val) in enumerate([("Year contributions",stats["total"]),("Active days",stats["active"]),("Last 30 days of year",stats["recent"]),("Best day",max(daily.values())),("Longest streak",f'{stats["longest"]} days')]):
        y=170+i*30;s.extend([t(880,y,label,14,p["muted"]),t(1185,y,val,18,p["green"],700,"end")])
    s+=[t(640,height-40,f'{stats["total"]} contributions',24,p["green"],700,"middle"),
        t(640,height-15,"Public GitHub calendar · private activity counts only when shared · column height = contributions",13,p["muted"],400,"middle")]
    return finish(s)
def wall(daily,theme):
    from dashboard import group_by_year,summarize
    p=DARK if theme=="dark" else LIGHT
    years=group_by_year(daily);height=110+sum(wall_panel_height(d) for d in years.values())
    s=start(1280,height,"All-time 3D contribution history",p)
    counts=summarize(daily)
    s+=[t(35,38,"FORGE & FANG STUDIOS · ALL-TIME CONTRIBUTIONS",18,p["cyan"],700),
        t(35,72,f'{counts["total"]} contributions since account creation',28,p["green"],700),
        t(1245,38,f"Calendar through {max(daily):%d %b %Y}",12,p["muted"],400,"end"),
        t(1245,70,f"{min(daily):%d %b %Y} – {max(daily):%d %b %Y}",13,p["muted"],400,"end")]
    peak=max(daily.values())
    offset=100
    for year,values in years.items():
        svg=wall_panel(values,theme,peak)
        s.append(f'<g transform="translate(0 {offset})">'+svg.split(">",1)[1].rsplit("</svg>",1)[0]+"</g>")
        offset+=wall_panel_height(values)
    return finish(s)

def snake(daily,theme):
    from dashboard import group_by_year
    p=DARK if theme=="dark" else LIGHT; peak=max(daily.values())
    years=group_by_year(daily);height=48+145*len(years)
    s=start(880,height,"All-time animated contribution snake",p)
    s.append(t(20,23,"CODE CONTRIBUTION MATRIX · ALL TIME",12,p["cyan"],700))
    for i,(year,year_days) in enumerate(years.items()):
        top=38+i*145; coordinates=[]
        s.append(t(20,top+53,str(year),10,p["muted"],700))
        for day,col,row,value in ordered(year_days):
            x,y=60+col*15,top+row*15
            s.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="2" fill="{shade(value,peak,theme=="dark")}"><title>{day.isoformat()}: {value} contributions</title></rect>')
            coordinates.append((col,row,x+6,y+6))
        points=[(x,y) for col,row,x,y in sorted(coordinates,key=lambda c:(c[0],c[1] if c[0]%2==0 else -c[1]))]
        if points:
            path="M "+" L ".join(f"{x},{y}" for x,y in points)
            s.append(f'<path d="{path}" fill="none" stroke="{p["pink"]}" stroke-width="7" opacity=".12" stroke-linecap="round" stroke-linejoin="round"/>')
            length=sum(math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(points,points[1:]))
            s.append(f'<style>@keyframes crawl{i}{{from{{stroke-dashoffset:60}}to{{stroke-dashoffset:-{length:.1f}}}}}.snake{i}{{animation:crawl{i} 35s linear infinite}}@media(prefers-reduced-motion:reduce){{.snake{i}{{animation:none;stroke-dashoffset:0}}}}</style><path class="snake{i}" d="{path}" fill="none" stroke="#ad50ff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="60 {length+60:.1f}" stroke-dashoffset="0"/>')
    s+= [t(20,height-15,f"{min(daily):%d %b %Y} – {max(daily):%d %b %Y} · {sum(daily.values())} contributions · animation visualizes the calendar",10,p["muted"])]
    return finish(s)
def mini(title,subtitle,rows,width=440,height=185):
    p=DARK;s=start(width,height,title,p)
    s+=[t(20,32,title,18,p["pink"],700),t(20,51,subtitle,10,p["muted"])]
    for i,(label,value) in enumerate(rows):
        y=78+i*23
        s += [t(20,y,label,12,p["fg"]),t(width-20,y,str(value),14,p["cyan"],700,"end")]
    return finish(s)
def trophies(daily,stats):
    p=DARK
    s=start(880,128,"Activity achievements",p)
    items=[("ALL-TIME TOTAL",stats["total"]),("ACTIVE DAYS",stats["active"]),("LAST 30 DAYS",stats["recent"]),("STREAK",stats["streak"]),("BEST STREAK",stats["longest"]),("PEAK DAY",max(daily.values()))]
    for i,(label,n) in enumerate(items):
        x=76+i*145
        s.append(f'<circle cx="{x}" cy="38" r="19" fill="{p["panel"]}" stroke="{p["green"]}"/>')
        s.append(f'<path d="M{x-10},34 L{x-7},44 L{x+7},44 L{x+10},34 L{x+5},39 L{x},31 L{x-5},39Z" fill="{p["green"]}"/>')
        s.extend([t(x,82,n,23,p["green"],700,"middle"),t(x,105,label,10,p["muted"],700,"middle")])
    return finish(s)
def pulse(daily):
    p=DARK;s=start(880,230,"Neural pulse: contributions over the latest 30 dates",p)
    series=list(sorted(daily.items()))[-30:]; peak=max(1,max(v for _,v in series))
    s+= [t(22,32,"FORGE & FANG · 30 DAY ACTIVITY",17,p["green"],700),
         t(22,53,"Daily contributions · public profile aggregates",11,p["muted"])]
    for n in range(0,5):
        y=180-n*28;s.append(f'<path d="M55 {y} H850" stroke="{p["edge"]}" stroke-dasharray="3 5"/>')
        s.append(t(42,y+4,f"{peak*n/4:.0f}",10,p["muted"],400,"end"))
    coords=[(55+795*i/max(1,len(series)-1),180-v/peak*112) for i,(_,v) in enumerate(series)]
    s.append('<polyline points="'+" ".join(f"{x:.1f},{y:.1f}" for x,y in coords)+f'" fill="none" stroke="{p["cyan"]}" stroke-width="2"/>')
    for i,((d,v),(x,y)) in enumerate(zip(series,coords)):
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{p["pink"]}"><title>{d.isoformat()}: {v} contributions</title></circle>')
        if i in (0,7,14,21,len(series)-1):s.append(t(x,201,d.strftime("%d %b"),10,p["muted"],400,"middle"))
    return finish(s)
def language_card(langs):
    p=DARK;s=start(440,166,"Public repository languages",p)
    s+=[t(20,30,"Public repository languages",17,p["pink"],700),
        t(20,48,"Public code only · private stack not ranked",10,p["muted"])]
    top=sorted(langs.items(),key=lambda kv:-kv[1])[:5];total=sum(langs.values())
    if not total:s.append(t(20,91,"No public language data available.",13,p["muted"]));return finish(s)
    colors=["#00f0ff","#39ff14","#ff507f","#9d7bff","#ffc65c","#8d8298"];offset=20
    shown=0
    for i,(name,value) in enumerate(top):
        w=400*value/total;s.append(rect(offset,63,w,9,colors[i]));offset+=w;shown+=value
        x=20+(i%2)*200;y=91+(i//2)*24
        s+=[rect(x,y-9,9,9,colors[i]),t(x+15,y,name,11,p["fg"]),t(x+186,y,f"{value/total:.1%}",11,p["muted"],400,"end")]
    if shown<total:s.append(rect(offset,63,400*(total-shown)/total,9,colors[-1]))
    return finish(s)

def widgets(daily,languages):
    from dashboard import summarize
    s=summarize(daily)
    return {
        "wall-dark.svg":wall(daily,"dark"),"wall-light.svg":wall(daily,"light"),
        "snake-dark.svg":snake(daily,"dark"),"snake-light.svg":snake(daily,"light"),
        "intel.svg":mini("Live Intel Feed","All-time public calendar contributions",[
            ("Total contributions",s["total"]),("Active days",s["active"]),("Last 30 days",s["recent"]),("Data through",f"{max(daily):%d %b %Y}")]),
        "streak.svg":mini("GitHub Activity Streak","All-time public calendar",[
            ("Current streak",f'{s["streak"]} days'),("Longest streak",f'{s["longest"]} days'),("Active days",s["active"]),("Total contributions",s["total"])]),
        "languages.svg":language_card(languages),"trophies.svg":trophies(daily,s),
        "milestones.svg":mini("Black-Ops Milestones","All-time public contribution statistics",[
            ("Best day",max(daily.values())),("Longest streak",f'{s["longest"]} days'),("Active days",s["active"]),("Last 30 days",s["recent"])],width=620),
        "pulse.svg":pulse(daily)
    }

def api_request(url,token=None):
    from urllib.parse import urlsplit
    p=urlsplit(url)
    account="ForgeAndFangStudio"
    if p.scheme!="https" or p.netloc!="api.github.com" or p.fragment:
        raise ValueError("Unexpected API destination")
    identity=p.path==f"/users/{account}" and not p.query
    repositories=p.path==f"/users/{account}/repos" and p.query=="per_page=100&type=owner"
    languages=re.fullmatch(f"/repos/{account}/[A-Za-z0-9_.-]+/languages",p.path) and not p.query
    if not (identity or repositories or languages):
        raise ValueError("Unexpected public API endpoint")
    headers={"Accept":"application/vnd.github+json","User-Agent":"ForgeAndFangStudio-profile-dashboard/1"}
    if token:
        headers["Authorization"]="Bearer "+token
    return Request(url,headers=headers,method="GET")

class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("Unexpected GitHub API redirect")

def get_json(url):
    req=api_request(url,os.environ.get("PROFILE_API_TOKEN"))
    with build_opener(RejectRedirects()).open(req,timeout=30) as r:
        return json.load(r)
def public_languages(account):
    base="https://api.github.com"
    repos=get_json(f"{base}/users/{account}/repos?per_page=100&type=owner")
    public=[r for r in repos if not r["private"] and not r["fork"] and r["owner"]["login"]==account]
    if len(public)>20:
        raise ValueError("More than 20 public repositories; update bounded aggregation before refreshing")
    counts={}
    for repo in public:
        name=repo["name"]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+",name):raise ValueError("Unexpected repo name")
        for lang,n in get_json(f"{base}/repos/{account}/{name}/languages").items():
            counts[lang]=counts.get(lang,0)+n
    return counts

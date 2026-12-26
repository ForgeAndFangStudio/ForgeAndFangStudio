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
def gap_strip(s,x,y,w,h,first,last,p):
    from timeline import gap_label,gap_description
    ident=f"gap-{first:%Y%m%d}"
    s.append(f'<g><title>{gap_description(first,last)}</title><defs><linearGradient id="{ident}"><stop stop-color="{p["edge"]}" stop-opacity=".95"/><stop offset=".5" stop-color="{p["edge"]}" stop-opacity=".08"/><stop offset="1" stop-color="{p["edge"]}" stop-opacity=".95"/></linearGradient></defs>')
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="url(#{ident})"/>')
    s.append(t(x+w/2,y+h/2-4,"//",14,p["cyan"],700,"middle"))
    s.append(t(x+w/2,y+h/2+12,gap_label(first,last),10,p["muted"],700,"middle"))
    s.append('</g>')

def wall(daily,theme):
    from dashboard import summarize
    from timeline import compact,gap_description,gap_label
    p=DARK if theme=="dark" else LIGHT
    cells,gaps,years=compact(daily);peak=max(daily.values())
    lastcol=max([c for _,c,_,_ in cells]+[c+1 for c,_,_ in gaps])
    stretch=max(1,min(1.6,36/max(1,lastcol)))
    width=max(1280,int((150+lastcol*20)*stretch+420));height=max(590,250+lastcol*11+95)
    stats=summarize(daily);s=start(width,height,"All-time 3D contribution history",p)
    s+=[t(35,42,"FORGE & FANG STUDIOS",17,p["cyan"],700),
        t(35,75,"3D CONTRIBUTION WALL · ALL TIME",28,p["fg"],700),
        t(width-35,38,f"{min(daily):%d %b %Y} – {max(daily):%d %b %Y}",12,p["muted"],400,"end")]
    # One diagonal calendar; zero-only multi-week gaps become fading break markers.
    s.append(f'<g transform="scale({stretch:.4f} 1)">')
    for c,first,last in gaps:
        x,y=150+c*20,210+c*11
        s.append(f'<g><title>{gap_description(first,last)}</title><defs><linearGradient id="wallgap-{c}" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{p["edge"]}"/><stop offset=".5" stop-color="{p["bg"]}" stop-opacity=".12"/><stop offset="1" stop-color="{p["edge"]}"/></linearGradient></defs>')
        s.append(polygon([(x,y),(x+36,y+20),(x-88,y+90),(x-124,y+70)],f"url(#wallgap-{c})"))
        s.append("</g>")
    for d,c,r,v in sorted(cells,key=lambda x:x[1]+x[2]):
        x,y=150+c*20-r*18,210+c*11+r*10
        h=2+(v/max(1,peak))**.60*105
        a,b,cc,dd=(x,y-h),(x+18,y+10-h),(x+1,y+19-h),(x-17,y+9-h)
        hue=(.02+(c/max(1,lastcol))*.88)%1
        rgb=colorsys.hsv_to_rgb(hue,.88 if v else .62,
            (.55+.45*(v/max(1,peak)) if v else .24) if theme=="dark" else (.65+.35*(v/max(1,peak)) if v else .90))
        color="#"+"".join(f"{round(vv*255):02x}" for vv in rgb)
        s.append(f'<g><title>{d.isoformat()}: {v} contributions</title>')
        s.extend([polygon([b,cc,(cc[0],cc[1]+h),(b[0],b[1]+h)],dim(color,.52)),
                  polygon([dd,cc,(cc[0],cc[1]+h),(dd[0],dd[1]+h)],dim(color,.72)),
                  polygon([a,b,cc,dd],color),'</g>'])
    s.append("</g>")
    for c,first,last in gaps:
        x,y=(150+c*20-124)*stretch,210+c*11+70
        s.append(f'<path d="M{x:.1f} {y:.1f} l-18 15" stroke="{p["cyan"]}" stroke-width="1.5" stroke-dasharray="3 3"/>')
        s.append(t(x-25,y+22,f"// {gap_label(first,last)} omitted",11,p["cyan"],700,"end"))
    for c,year in years:
        x,y=(174+c*20)*stretch,132+c*11
        s.append(f'<g transform="translate({x} {y}) rotate(29)">{t(0,0,year,15,p["cyan"],700)}</g>')
    panelx=width-372
    s += [f'<rect x="{panelx}" y="100" width="337" height="224" rx="12" fill="{p["panel"]}" stroke="{p["edge"]}"/>',
          t(panelx+22,134,"ENGINEERING SIGNAL",16,p["cyan"],700)]
    for i,(label,val) in enumerate([("All-time contributions",stats["total"]),("Active days",stats["active"]),("Last 30 days",stats["recent"]),("Best day",peak),("Longest streak",f'{stats["longest"]} days')]):
        y=170+i*30;s.extend([t(panelx+22,y,label,14,p["muted"]),t(width-57,y,val,18,p["green"],700,"end")])
    s += [t(width/2,height-47,f'{stats["total"]} contributions since account creation',24,p["green"],700,"middle"),
          t(width/2,height-22,"All public + shared private activity · // marks omitted zero-activity weeks · bar height = count",12,p["muted"],400,"middle")]
    return finish(s)

def snake(daily,theme):
    from timeline import compact,snake_route
    p=DARK if theme=="dark" else LIGHT;peak=max(daily.values())
    cells,gaps,years=compact(daily)
    lastcol=max([c for _,c,_,_ in cells]+[c+1 for c,_,_ in gaps]);stride=max(15,min(28,780//(lastcol+1)));size=stride-3
    width=max(880,60+(lastcol+1)*stride+28);height=97+7*stride
    top=55;left=(width-(lastcol+1)*stride)//2; s=start(width,height,"All-time animated contribution snake",p)
    s.append(t(20,24,"CODE CONTRIBUTION MATRIX · ALL TIME",12,p["cyan"],700))
    s.append(t(width-20,24,f"{sum(daily.values())} contributions",12,p["green"],700,"end"))
    for c,year in years:s.append(t(left+c*stride,top-9,year,10,p["muted"],700))
    for c,first,last in gaps:gap_strip(s,left+c*stride,top,2*stride-3,7*stride-3,first,last,p)
    # A continuous serpentine path visits each real cell exactly once; it never revisits a coordinate.
    route=snake_route(cells)
    points=[(left+c*stride+size/2,top+r*stride+size/2) for _,c,r,_ in route]
    points.insert(0,(points[0][0]-stride,points[0][1]))
    distances=[0.]
    for a,b in zip(points,points[1:]):distances.append(distances[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
    total=distances[-1];travel=max(10.,min(75.,total/62));duration=travel+2
    times=[d/total*travel/duration for d in distances]
    arrivals={cell[0]:times[i+1] for i,cell in enumerate(route)}
    # A muted empty tile remains after each real food tile disappears.
    for d,c,r,v in cells:
        x,y=left+c*stride,top+r*stride
        s.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="3" fill="{shade(0,peak,theme=="dark")}"><title>{d.isoformat()}: {v} contributions</title></rect>')
        if v:
            hit=arrivals[d]
            s.append(f'<rect class="food" x="{x}" y="{y}" width="{size}" height="{size}" rx="3" fill="{shade(v,peak,theme=="dark")}"><animate attributeName="opacity" values="1;0;0" keyTimes="0;{hit:.8f};1" calcMode="discrete" dur="{duration:.4f}s" repeatCount="indefinite"/></rect>')
    path="M "+" L ".join(f"{x},{y}" for x,y in points)
    # Growth is measured in eaten contribution cells, not fictitious commits. Unique path
    # makes the trail collision-free, with a short end hold before all cells reset.
    eaten=0;lengths=[0.];offsets=[0.]
    for i,(_,_,_,v) in enumerate(route,1):
        eaten+=bool(v)
        body=min(distances[i],stride*(1+eaten*.45))
        lengths.append(body);offsets.append(body-distances[i])
    keytimes=";".join(f"{v:.8f}" for v in times+[1.])
    dashvals=";".join(f"{v:.4f} {total+stride:.4f}" for v in lengths+[lengths[-1]])
    offsetsvals=";".join(f"{v:.4f}" for v in offsets+[offsets[-1]])
    dur=f'{duration:.4f}s'
    s.append(f'<g class="animated-snake"><path class="snake-body" d="{path}" fill="none" stroke="#ad50ff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="0 {total+stride:.4f}"><animate attributeName="stroke-dasharray" values="{dashvals}" keyTimes="{keytimes}" dur="{dur}" repeatCount="indefinite"/><animate attributeName="stroke-dashoffset" values="{offsetsvals}" keyTimes="{keytimes}" dur="{dur}" repeatCount="indefinite"/></path>')
    # Same arrival times as the cell-eating sequence; SMIL works in browser SVG images.
    motions=";".join(f"{d/total:.8f}" for d in distances+[total])
    s.append(f'<g><circle r="6" fill="#dba3ff"/><circle cx="2" cy="-2" r="1.2" fill="#210d36"/><circle cx="2" cy="2" r="1.2" fill="#210d36"/><animateMotion path="{path}" keyPoints="{motions}" keyTimes="{keytimes}" calcMode="linear" rotate="auto" dur="{dur}" repeatCount="indefinite"/></g></g>')
    s.append('<style>@media(prefers-reduced-motion:reduce){.animated-snake,.food{display:none}}</style>')
    # Keep one static colored calendar visible in reduced-motion mode.
    s.append('<g class="static-food" style="display:none">')
    for d,c,r,v in cells:
        if v:s.append(rect(left+c*stride,top+r*stride,size,size,shade(v,peak,theme=="dark")))
    s.append('</g><style>@media(prefers-reduced-motion:reduce){.static-food{display:inline!important}}</style>')
    s += [t(20,height-24,f"{min(daily):%d %b %Y} – {max(daily):%d %b %Y} · // = omitted zero-activity weeks",10,p["muted"]),
          t(20,height-9,"Snake eats one active-day tile and grows; the board resets at the end.",10,p["muted"])]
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

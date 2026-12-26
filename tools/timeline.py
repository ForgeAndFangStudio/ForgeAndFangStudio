"""One chronological calendar axis; collapse only runs of four or more entirely empty weeks."""
import datetime as dt
from collections import defaultdict

def compact(daily):
    first=min(daily); sunday=first-dt.timedelta(days=(first.weekday()+1)%7)
    weeks=defaultdict(list)
    for day,n in sorted(daily.items()):
        week,row=divmod((day-sunday).days,7)
        weeks[week].append((day,row,n))
    cells=[]; gaps=[]; years=[]; year_seen=set(); col=0; i=0
    while i<=max(weeks):
        run=i
        while 0<run<max(weeks) and len(weeks[run])==7 and all(n==0 for _,_,n in weeks[run]):
            run+=1
        if run-i>=4:
            gaps.append((col,weeks[i][0][0],weeks[run-1][-1][0]))
            col+=2; i=run
            continue
        for day,row,n in weeks[i]:
            cells.append((day,col,row,n))
            if day.year not in year_seen:
                years.append((col,day.year));year_seen.add(day.year)
        col+=1;i+=1
    return cells,gaps,years

def snake_route(cells):
    columns=defaultdict(list)
    for cell in cells: columns[cell[1]].append(cell)
    return [cell for i,col in enumerate(sorted(columns)) for cell in
            sorted(columns[col],key=lambda cell:cell[2],reverse=bool(i%2))]

def gap_label(first,last):
    weeks=((last-first).days+1)//7
    return f"{weeks}w"

def gap_description(first,last):
    return f"{gap_label(first,last)} zero-activity weeks omitted: {first.isoformat()} – {last.isoformat()}"

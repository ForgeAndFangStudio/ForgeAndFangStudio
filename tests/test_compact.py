import datetime as dt
import sys
from pathlib import Path
from unittest import TestCase
from xml.etree import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from timeline import compact, snake_route
from dashboard import render
from classic_widgets import wall,snake

class CompactTests(TestCase):
    def test_only_zero_weeks_are_collapsed_and_years_retained(self):
        first=dt.date(2025,10,19); last=dt.date(2026,12,26)
        daily={first+dt.timedelta(days=i):0 for i in range((last-first).days+1)}
        daily[first]=8;daily[last]=4;daily[dt.date(2025,10,25)]=9
        cells,gaps,years=compact(daily)
        visible={d:n for d,c,r,n in cells}
        self.assertEqual({d:n for d,n in daily.items() if n},{d:n for d,n in visible.items() if n})
        self.assertEqual(set(visible)|{d for _,start,end in gaps for d in daily if start<=d<=end},set(daily))
        self.assertTrue(all(daily[d]==0 for _,start,end in gaps for d in daily if start<=d<=end))
        self.assertEqual([y for _,y in years],[2025,2026])
        self.assertLess(max(c for d,c,r,n in cells),10)
        for svg in (wall(daily,"dark"),snake(daily,"dark"),render(daily,"dark")):
            ET.fromstring(svg)
            self.assertIn("zero-activity",svg)
            for d,n in daily.items():
                if n:self.assertIn(f"{d}: {n} contributions",svg)
    def test_route_unique_and_consumes_all_food(self):
        start=dt.date(2026,1,1)
        daily={start+dt.timedelta(days=i):i%3 for i in range(140)}
        cells,_,_=compact(daily)
        route=snake_route(cells)
        self.assertEqual(len(route),len(cells))
        self.assertEqual(len(set((c,r) for d,c,r,n in route)),len(cells))
        self.assertEqual(sum(n for d,c,r,n in route),sum(daily.values()))
        svg=snake(daily,"dark")
        root=ET.fromstring(svg)
        ns={"s":"http://www.w3.org/2000/svg"}
        food=root.findall(".//s:rect[@class='food']/s:animate",ns)
        self.assertEqual(len(food),sum(bool(n) for n in daily.values()))
        grows=root.find(".//s:path[@class='snake-body']/s:animate[@attributeName='stroke-dasharray']",ns)
        self.assertIsNotNone(grows)
        vals=[float(v.split()[0]) for v in grows.attrib["values"].split(";")]
        self.assertGreater(max(vals),min(vals))
    def test_empty_account_retains_boundary_weeks(self):
        start=dt.date(2026,1,4)
        daily={start+dt.timedelta(days=i):0 for i in range(70)}
        cells,gaps,_=compact(daily)
        self.assertEqual(cells[0][0],min(daily))
        self.assertEqual(cells[-1][0],max(daily))
        self.assertTrue(gaps)
        for svg in (wall(daily,"dark"),snake(daily,"dark"),render(daily,"dark")):
            ET.fromstring(svg)

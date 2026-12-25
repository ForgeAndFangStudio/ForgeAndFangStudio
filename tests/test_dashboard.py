import datetime as dt
import sys
from pathlib import Path
from unittest import TestCase, main
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from dashboard import parse_calendar, summarize, render

class DashboardTests(TestCase):
    def test_tooltips_are_matched_by_identifier(self):
        markup = '<td id="day-a" data-date="2026-12-20"></td><td data-date="2026-12-21" id="day-b"></td><tool-tip for="day-b">12 contributions on December 21st.</tool-tip><tool-tip for="day-a">No contributions on December 20th.</tool-tip>'
        self.assertEqual(parse_calendar(markup), {dt.date(2026, 12, 20):0, dt.date(2026, 12, 21):12})
    def test_invalid_calendar_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_calendar('<td id="day-a" data-date="2026-12-20"></td>')
    def test_stats_and_valid_svg(self):
        dates = [dt.date(2026,12,20)+dt.timedelta(days=i) for i in range(6)]
        daily = dict(zip(dates,[0,3,2,0,15,1]))
        self.assertEqual(summarize(daily), {"total":21,"active":4,"recent":21,"streak":2,"longest":2})
        for theme in ("dark","light"):
            svg=render(daily,theme)
            ET.fromstring(svg)
            for value in ('21','2026-12-24: 15 contributions','Forge'):
                self.assertIn(value, svg)

if __name__ == "__main__":
    main()

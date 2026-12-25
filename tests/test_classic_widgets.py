import datetime as dt
import sys
from pathlib import Path
from unittest import TestCase, main
from xml.etree import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from classic_widgets import widgets

class ClassicWidgetTests(TestCase):
    def test_all_widgets_render_public_data_as_valid_svg(self):
        d=dt.date(2026,12,1)
        daily={d+dt.timedelta(days=i): i%4 for i in range(30)}
        results=widgets(daily,{"Python":300,"Shell":100})
        self.assertEqual(len(results),10)
        for path,svg in results.items():
            root=ET.fromstring(svg)
            self.assertTrue(root.tag.endswith("svg"),path)
        self.assertIn("2026-12-03: 2 contributions",results["wall-dark.svg"])
        self.assertIn("Python",results["languages.svg"])
        self.assertIn("43",results["intel.svg"])
        self.assertIn("2026-12-03: 2 contributions",results["snake-dark.svg"])
    def test_languages_empty_does_not_invent_data(self):
        d=dt.date(2026,12,1)
        result=widgets({d:0},{})
        self.assertIn("No public language data",result["languages.svg"])
if __name__=="__main__":
    main()

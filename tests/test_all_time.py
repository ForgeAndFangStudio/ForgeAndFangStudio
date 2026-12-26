import datetime as dt
import sys
from pathlib import Path
from unittest import TestCase
from xml.etree import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from dashboard import collect_history,render,summarize
from classic_widgets import widgets,api_request

def annual(year):
    start=dt.date(year,1,1); end=dt.date(year,12,31)
    return {start+dt.timedelta(days=i):0 for i in range((end-start).days+1)}

class HistoryTests(TestCase):
    def test_account_date_boundaries_and_inclusive_totals(self):
        opened=dt.date(2025,8,6); today=dt.date(2026,12,26)
        d25=annual(2025); d26=annual(2026)
        d25[opened]=303; d26[today]=85
        years=[]
        def fetch(year):
            years.append(year)
            return {2025:d25,2026:d26}[year]
        history=collect_history(opened,today,fetch)
        self.assertEqual(years,[2025,2026])
        self.assertEqual((min(history),max(history)),(opened,today))
        self.assertEqual(len(history),(today-opened).days+1)
        self.assertEqual(summarize(history)["total"],388)
        for result in (render(history,"dark"),widgets(history,{})["wall-dark.svg"],widgets(history,{})["snake-dark.svg"]):
            ET.fromstring(result)
            self.assertIn("2025-08-06: 303 contributions", result)
            self.assertIn("2026-12-26: 85 contributions", result)
            self.assertIn("388",result)
            self.assertNotIn("2026-12-31:",result)
    def test_missing_or_wrong_annual_window_fails(self):
        data=annual(2025);del data[dt.date(2025,9,1)]
        with self.assertRaises(ValueError):
            collect_history(dt.date(2025,8,6),dt.date(2025,12,26),lambda y:data)
    def test_leap_year_and_missing_precreation_values(self):
        data=annual(2024);data[dt.date(2024,2,29)]=3
        h=collect_history(dt.date(2024,2,29),dt.date(2024,3,1),lambda y:data)
        self.assertEqual(len(h),2)
        self.assertEqual(sum(h.values()),3)

    def test_api_token_allowed_only_for_public_github_endpoints(self):
        token="fake-test-token"
        req=api_request("https://api.github.com/users/ForgeAndFangStudio",token)
        self.assertEqual(req.get_header("Authorization"),"Bearer "+token)
        for url in ("https://example.com/users/ForgeAndFangStudio","https://api.github.com/user/repos","https://api.github.com/repos/ForgeAndFangStudio/private-repo/contents"):
            with self.assertRaises(ValueError):
                api_request(url,token)

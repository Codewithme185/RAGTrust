import unittest
import sys
sys.path.insert(0,"src")
from streamlit.testing.v1 import AppTest


class DashboardTests(unittest.TestCase):
    def test_pages(self):
        app = AppTest.from_file("../src/dashboard.py",default_timeout=420).run()
        self.assertFalse(app.exception)
        for page in ["Benchmarks","Errors","Search","Answers"]:
            app.sidebar.radio[0].set_value(page).run()
            self.assertFalse(app.exception)


            if page in ("Search","Answers"):
                app.button[0].click().run()
                self.assertFalse(app.exception)

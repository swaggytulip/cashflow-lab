"""Navigation checks for the About page and the simulator."""
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class NavigationTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(Path(__file__).with_name("app.py").resolve()), default_timeout=45)

    def press(self, name):
        next(button for button in self.app.button if button.label == name).click().run()
        self.assertFalse(self.app.exception)

    def test_about_link_and_actions(self):
        self.app.query_params["page"] = "about"
        self.app.run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.session_state.page, "About")
        self.press("Try the tutorial")
        self.assertEqual(self.app.session_state.page, "Tutorial")
        self.press("About")
        self.press("See methods and data")
        self.assertEqual(self.app.session_state.page, "Explore")
        self.assertEqual(self.app.session_state.detail, "How it works")

    def test_dashboard_direct_link(self):
        self.app.query_params["page"] = "overview"
        self.app.run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.session_state.page, "Overview")

    def test_about_preserves_edits(self):
        self.app.run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.session_state.page, "About")
        self.assertEqual(self.app.button[0].label, "About")
        self.press("Open simulator")
        self.assertEqual(self.app.session_state.page, "Overview")
        self.press("Edit numbers")
        self.app.number_input(key="edit_cash").set_value(3910.0)
        self.press("Update results")
        self.press("About")
        self.press("Open simulator")
        self.assertEqual(self.app.session_state.page, "Overview")
        self.assertEqual(self.app.session_state["_current"]["buy"]["extra"], 0)


if __name__ == "__main__":
    unittest.main()

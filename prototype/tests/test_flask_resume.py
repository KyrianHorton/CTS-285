"""US-04 feature tests and change-impact tests (Module 5 extension).

Run from the prototype folder:
    python -m unittest discover tests

Feature evidence: US-04 AC1 and AC2 through the running Flask app.
Change-impact evidence: behaviors that worked before the extension.
"""

import re
import unittest

from dataman.store import InMemoryStore
from web import create_app


class ResumeTest(unittest.TestCase):
    def setUp(self):
        self.store = InMemoryStore()
        self.app = create_app(store=self.store, secret_key="test")
        self.client = self.app.test_client()

    def post(self, url, **data):
        return self.client.post(url, data=data, follow_redirects=True).get_data(as_text=True)

    def get(self, url):
        return self.client.get(url, follow_redirects=True).get_data(as_text=True)

    def key(self):
        with self.client.session_transaction() as cookie:
            return cookie.get("practice_key")

    def close_browser(self):
        """A browser deletes cookies that have no expiry date when it
        closes (session cookies). Persistent cookies are kept."""
        cookie = self.client.get_cookie("session")
        if cookie is not None and cookie.expires is None:
            self.client.delete_cookie("session")

    def answer_some_problems(self):
        """A1 correct, then one wrong answer on A2 (2 attempts left)."""
        self.post("/start")
        self.post("/answer", answer="12")
        self.post("/next")
        self.post("/answer", answer="1")

    @staticmethod
    def problem_id(html):
        return re.search(r'data-problem-id="(\w+)"', html).group(1)


class US04FeatureEvidence(ResumeTest):
    def test_leave_and_return_shows_saved_state(self):            # AC1
        self.answer_some_problems()
        page = self.get("/")                       # learner leaves the page
        self.assertIn("Practice in progress", page)
        self.assertIn("Problem 2 of 3", page)
        self.assertIn("Problems finished: 1", page)
        self.assertIn("Attempts remaining on this problem: 2", page)

    def test_resume_matches_state_before_interruption(self):      # AC2
        self.answer_some_problems()
        self.get("/")
        page = self.get("/practice")               # Resume practice
        self.assertEqual(self.problem_id(page), "A2")
        self.assertIn("Attempts remaining: 2", page)

    def test_close_browser_and_return_keeps_saved_state(self):    # AC1, AC2
        self.answer_some_problems()
        self.close_browser()
        page = self.get("/")
        self.assertIn("Practice in progress", page)
        self.assertIn("Attempts remaining on this problem: 2", page)

    def test_attempts_before_interruption_count_in_results(self): # AC2 + US-03
        self.answer_some_problems()
        self.close_browser()
        self.get("/")
        self.post("/answer", answer="15")          # A2 correct on 2nd attempt
        self.post("/next")
        self.post("/answer", answer="16")
        page = self.post("/next")
        self.assertIn("Correct: 3 of 3", page)
        self.assertRegex(page, r"<td>A2</td><td>2</td>")

    def test_viewing_saved_progress_does_not_use_attempts(self):
        self.answer_some_problems()
        self.get("/")
        self.get("/")
        session = self.store.load_session(self.key())
        self.assertEqual(session.states["A2"].attempts_used, 1)

    def test_start_over_discards_old_session(self):
        self.answer_some_problems()
        old_key = self.key()
        page = self.post("/start")                 # Start over
        self.assertIsNone(self.store.load_session(old_key))
        self.assertEqual(self.problem_id(page), "A1")
        self.assertIn("Attempts remaining: 3", page)

    def test_server_restart_is_reported_not_hidden(self):
        """Known limit: in-memory state does not survive a restart."""
        self.answer_some_problems()
        self.app.extensions["dataman_store"] = InMemoryStore()
        page = self.get("/practice")               # redirected to /
        self.assertIn("SAVED PRACTICE NOT FOUND", page)
        self.assertIn("Start practice", page)


class ChangeImpactEvidence(ResumeTest):
    """Behaviors that worked before US-04, rechecked after it."""

    def test_new_visitor_still_sees_start_practice(self):
        page = self.get("/")
        self.assertIn("Start practice", page)
        self.assertNotIn("Practice in progress", page)
        self.assertNotIn("SAVED PRACTICE NOT FOUND", page)

    def test_finished_set_offers_results_not_resume(self):
        self.post("/start")
        for answer in ("12", "15", "16"):
            self.post("/answer", answer=answer)
            self.post("/next")
        page = self.get("/")
        self.assertIn("See results", page)
        self.assertNotIn("Resume practice", page)

    def test_practice_again_from_results_starts_clean(self):
        self.post("/start")
        for answer in ("12", "15", "16"):
            self.post("/answer", answer=answer)
            self.post("/next")
        page = self.post("/start")                 # Practice again
        self.assertEqual(self.problem_id(page), "A1")
        self.assertIn("Attempts remaining: 3", page)


if __name__ == "__main__":
    unittest.main()

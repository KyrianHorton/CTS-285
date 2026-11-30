"""Acceptance tests run against the working Flask app (Module 5).

These send real HTTP requests through Flask's test client, so they test
routes + templates + state boundary + logic together, not logic alone.

Run from the prototype folder:
    python -m unittest discover tests

Carried-forward acceptance criterion under test: US-02 (FR-3), with
US-01 and US-03 checks on the same path.
"""

import re
import unittest

from dataman.store import InMemoryStore
from web import create_app


class FlaskPracticeTest(unittest.TestCase):
    def setUp(self):
        self.store = InMemoryStore()
        self.app = create_app(store=self.store, secret_key="test")
        self.client = self.app.test_client()

    # --- helpers -----------------------------------------------------
    def start(self):
        return self.client.post("/start", follow_redirects=True).get_data(as_text=True)

    def answer(self, value):
        return self.client.post("/answer", data={"answer": value},
                                follow_redirects=True).get_data(as_text=True)

    def next(self):
        return self.client.post("/next", follow_redirects=True).get_data(as_text=True)

    def server_session(self):
        with self.client.session_transaction() as cookie:
            return self.store.load_session(cookie["practice_key"])

    @staticmethod
    def problem_id(html):
        return re.search(r'data-problem-id="(\w+)"', html).group(1)


class CompleteUserPath(FlaskPracticeTest):
    def test_same_run_as_module_4(self):
        """Same inputs as the M4 README sample run: 12, abc, 14, 13, 10, 16."""
        page = self.start()
        self.assertIn("7 + 5 = ?", page)
        self.assertIn("CORRECT - Nice work.", self.answer("12"))
        self.next()
        self.assertIn("NOT A NUMBER", self.answer("abc"))
        self.assertIn("Attempts remaining: 2", self.answer("14"))
        self.assertIn("Attempts remaining: 1", self.answer("13"))
        self.assertIn("The correct answer is 15.", self.answer("10"))
        self.next()
        self.assertIn("CORRECT", self.answer("16"))
        page = self.next()
        self.assertIn("Correct: 2 of 3", page)
        self.assertRegex(page, r"<td>A2</td><td>3</td>\s*<td>answer revealed</td>")


class US01FeedbackInFlask(FlaskPracticeTest):
    def test_feedback_shown_before_next_problem(self):          # AC1, AC2
        self.start()
        page = self.answer("12")
        self.assertEqual(self.problem_id(page), "A1")
        self.assertIn("CORRECT - Nice work.", page)
        self.assertEqual(self.problem_id(self.next()), "A2")

    def test_incorrect_feedback_is_text_labelled(self):         # AC3, AC5
        self.start()
        self.assertIn("INCORRECT - Try again.", self.answer("1"))

    def test_page_structure_supports_keyboard_use(self):        # AC4 (partial)
        self.start()
        page = self.answer("1")
        self.assertIn('<label for="answer">', page)
        self.assertIn('role="status"', page)
        self.assertIn("autofocus", page)
        self.assertNotIn("tabindex", page)
        self.assertLess(page.index('id="feedback"'), page.index("<form"))


class US02AttemptsInFlask(FlaskPracticeTest):
    def test_attempts_visible_when_problem_shown(self):         # AC1
        self.assertIn("Attempts remaining: 3", self.start())

    def test_incorrect_answer_drops_attempts_by_one(self):      # AC2
        self.start()
        page = self.answer("1")
        self.assertIn("Attempts remaining: 2", page)
        self.assertIn('id="answer"', page)        # learner can try again

    def test_last_incorrect_attempt_reveals_answer(self):       # AC3
        self.start()
        self.answer("1")
        self.answer("1")
        page = self.answer("1")
        self.assertIn("INCORRECT - No attempts remain. The correct answer is 12.", page)
        self.assertNotIn('id="answer"', page)

    def test_refresh_does_not_use_an_attempt(self):
        self.start()
        self.answer("1")
        self.client.get("/practice")
        self.client.get("/practice")
        self.assertEqual(self.server_session().states["A1"].attempts_used, 1)

    def test_resubmit_after_correct_is_not_counted(self):       # AC4
        """In a browser the learner can go Back, or use a second tab, and
        post an answer again for a problem that is already finished."""
        self.start()
        self.answer("12")
        page = self.answer("5")
        self.assertIn("ALREADY FINISHED", page)
        self.assertNotIn("Try again", page)
        self.assertEqual(self.server_session().states["A1"].attempts_used, 1)

    def test_resubmit_after_reveal_is_not_counted(self):        # AC3 + AC4
        self.start()
        for _ in range(3):
            self.answer("1")
        self.answer("1")
        self.assertEqual(self.server_session().states["A1"].attempts_used, 3)


class US03ResultsInFlask(FlaskPracticeTest):
    def test_results_not_shown_mid_set(self):                   # AC3
        self.start()
        self.answer("12")
        response = self.client.get("/results")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/practice"))


class StateBoundary(FlaskPracticeTest):
    def test_cookie_holds_only_key_and_display_state(self):
        # Revised in the US-04 extension: the cookie is now persistent,
        # so Flask adds its own "_permanent" flag. The rule being tested
        # is unchanged: no attempts or progress are stored in the cookie.
        self.start()
        self.answer("1")
        with self.client.session_transaction() as cookie:
            self.assertEqual(set(cookie) - {"_permanent"},
                             {"practice_key", "last_feedback"})
            self.assertNotIn("attempts_used", str(dict(cookie)))

    def test_lost_server_state_returns_to_start(self):
        """Server restart = empty store. Expected FR-1 gap, not a crash."""
        self.start()
        self.app.extensions["dataman_store"] = InMemoryStore()
        response = self.client.get("/practice")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/"))


if __name__ == "__main__":
    unittest.main()

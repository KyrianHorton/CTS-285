# M5 Feature Extension Decision — US-04 Resume Practice

## Before coding

| Evidence | What it says |
|---|---|
| **Story / requirement** | US-04 *Preserve practice state between sessions* → FR-1. Source need: E1 (teachers said students pause practice and return later). |
| **Acceptance criteria** | US-04 AC1: *Given a learner has answered some problems in a practice set, when the session is interrupted and the same learner returns, then the learner's saved practice state is available.* US-04 AC2: *problems already answered and remaining attempts match what they were before the interruption.* |
| **Why this story** | It is the only backlog story not yet built, and it connects directly to the M5 work. The M5 finding chose to keep `PracticeSession` on the server and put a key in the cookie, and `store.py` already had `save_session` / `load_session` stubbed for US-04. |
| **Logic to reuse** | `PracticeSession` and `ProblemState` already hold everything AC2 needs (`current_index`, `attempts_used`, `solved`, `revealed`). `attempts_remaining()` and `is_set_finished()` already exist. No answer or attempt rule should change. |
| **Route / interface change** | The start page (`/`) must notice a practice set in progress and offer **Resume** or **Start over**. Right now it only shows *Start practice*, which would replace the learner's progress. |
| **State / data** | Read: the saved `PracticeSession` for this browser's key. Preserve: attempts and position. Change: *Start over* must discard the old session, not just leave it behind in memory. |
| **Uncertainty to test** | Does the M5 state boundary survive a real interruption? The M5 cookie was never tested for anything except staying on the page. Closing the browser and server restarts are untested. |

**Scope limit (from the backlog and the assignment):** US-04 was deferred because of Open Question 3 (learner identity) and because there is no database. This extension does **not** add a database or accounts. "Same learner" is treated as "same browser", and the saved state lasts as long as the server is running. Anything beyond that is recorded below as an unresolved need, not built.

## What changed, by responsibility

| Layer | Change | File |
|---|---|---|
| **Flask (coordination)** | `GET /` reads saved progress and shows **Resume practice** / **Start over**, or **See results** if the set is done. Practice page has a *Leave practice* link. No new routes were needed. | `prototype/web/routes.py`, `web/templates/index.html`, `web/templates/practice.html` |
| **Business logic (rule)** | New `resume_point()` reports where a saved set picks up (problem number, problems finished, attempts remaining). It only reads state, so looking at saved progress cannot use an attempt. No answer or attempt rule changed. | `prototype/dataman/logic.py` |
| **State / data** | New `store.delete_session()` so *Start over* discards the old session. The key cookie is now persistent (7 days). A server restart is detected and shown as a text notice. | `prototype/dataman/store.py`, `web/state.py`, `web/__init__.py` |

## Test result and evaluation

Tests: `prototype/tests/test_flask_resume.py` (feature + change-impact), plus `US04ResumePoint` in `test_logic.py`.

**Feature evidence: one criterion passed right away, one failed.**

| Interruption | US-04 AC1/AC2 result (first run) |
|---|---|
| Learner leaves the page and comes back | Pass: *Problem 2 of 3. Problems finished: 1. Attempts remaining on this problem: 2.* Resume returns to A2 with 2 attempts. |
| Learner **closes the browser** and comes back | **Fail**: plain *Start practice* page, no saved progress, no notice (`test_close_browser_and_return_keeps_saved_state`, `test_attempts_before_interruption_count_in_results`). |

The failing tests are kept in the commit *"M5 extension: Add US-04 feature and change-impact tests"*.

**Cause:** the `PracticeSession` was still in server memory, but the browser had deleted the key to it. The response header was `Set-Cookie: session=…; HttpOnly; Path=/` with **no `Expires`**, so it was a browser-session cookie.

**Classification: a design decision that now needs revision (state boundary).** It was not a coding defect in the new feature. The M5 finding decided *what* goes in the cookie (only a key) but never decided *how long* the cookie lives. That was fine while practice only happened in one sitting. US-04 is exactly the case where it matters.

**Revision:** the cookie is now persistent (`session.permanent = True`, 7-day lifetime). The header now reads `…; Expires=Mon, 07 Dec 2026 …`. Both failing tests pass. The M5 state decision is updated in the `web/state.py` docstring.

**Change-impact evidence: one old test broke, the behavior did not.**
- After the revision, the M5 test `test_cookie_holds_only_key_and_display_state` failed because Flask adds a `_permanent` flag to persistent cookies.
- That flag controls lifetime only, and no attempts or progress went into the cookie, so the M5 boundary rule still holds. The test was checking an exact list of keys instead of the rule. **Revised the test** to check the rule (commit *"M5 extension: Revise M5 cookie test to check the rule, not exact keys"*).
- Rechecked and still working: the full M4 sample run in Flask, all US-01/02/03 tests, resubmitting a finished problem still not counted, results hidden mid-set, new visitors see *Start practice*, *Practice again* starts clean, and the text app (`python app.py`) still gives *Correct: 2 of 3*.
- **Result: 38 of 38 tests pass.**

## Kept, revised, deferred, next question

- **Kept:** all M5 answer/attempt rules and the "server holds state, cookie holds a key" boundary.
- **Revised:** cookie lifetime (M5 state decision) and the M5 cookie test (now checks the rule).
- **Deferred (unresolved implementation need):** saved practice does **not** survive a server restart, because state is in memory only. The app now shows *SAVED PRACTICE NOT FOUND* instead of hiding it (`test_server_restart_is_reported_not_hidden`). Real persistence needs a storage decision, and no database was added (per assignment and backlog). US-04 is therefore **partially met**: same browser, while the server runs.
- **Next question:** "same learner" is currently "same browser". A student who switches from a school Chromebook to a home computer (E2) gets no saved state. That still waits on **Open Question 3** (learner accounts) and Q1 (devices). The 7-day cookie lifetime is a prototype value with no evidence behind it and needs stakeholder confirmation, like the attempt limit.

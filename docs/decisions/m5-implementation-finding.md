# M5 Implementation Finding

## Slice and criterion carried forward

- **Product slice:** the M4 practice loop (answer → feedback → retry with attempts shown → reveal → results). Stories US-01, US-02, US-03.
- **Acceptance criterion tested:** US-02 AC4 (FR-3): *Given a learner submits a correct answer, when feedback is shown, then no further attempts are counted for that problem.* US-02 AC1–AC3, US-01, and US-03 AC3 were tested on the same path.
- **Where the test lives:** `prototype/tests/test_flask_practice.py`, class `US02AttemptsInFlask`. These tests send real requests through Flask (routes, templates, state, and logic together).

## What Flask confirmed

- **The logic moved without being rebuilt.** `dataman/logic.py` is still the only place that checks answers or changes attempt counts. `web/routes.py` reads the form, calls `submit_answer`, `advance`, and `get_results`, and picks a page. `app.py` (text) and the Flask routes call the same functions.
- **The M4 behavior still holds.** `test_same_run_as_module_4` sends the M4 sample inputs (`12`, `abc`, `14`, `13`, `10`, `16`) through Flask and gets the same result: *Correct: 2 of 3*, A2 with 3 attempts, answer revealed.
- **The text labels carried over (NFR-2).** The Flask messages use the same CORRECT / INCORRECT / NOT A NUMBER labels as M4.

## What Flask exposed

**Observed (before the fix):** After a correct answer on A1, a second answer posted for A1 was still counted. This happens in a browser when the learner uses the Back button or has a second tab open.

| Step | Expected (US-02 AC4) | Observed in Flask |
|---|---|---|
| Post `12` for A1 | CORRECT, attempts stop | `CORRECT - Nice work.` |
| Post `5` for A1 again | Not counted | `INCORRECT - Try again. Attempts remaining: 1`, shown next to the Next problem button |
| Finish the set | A1: 1 attempt | Results showed **A1: 2 attempts** |

After a reveal, the same thing pushed A1 to **4 attempts with a limit of 3**. Two tests failed: `test_resubmit_after_correct_is_not_counted` (`2 != 1`) and `test_resubmit_after_reveal_is_not_counted` (`4 != 3`). These failing tests are kept in the commit *"M5: Add acceptance tests against the running Flask app"*.

**Classification: a coding defect, exposed by a design assumption that no longer holds.**

- *Coding defect:* `submit_answer()` never checked whether the current problem was already finished.
- *Why M4 did not catch it:* in `app.py`, the loop `while not session.states[...].finished` was the only thing stopping a second answer. The interface was quietly enforcing part of the attempt rule. That is the M4 assumption that broke. In Flask each request stands alone, and the browser decides what gets sent.
- *Not a state/data problem:* the state boundary worked as designed. The counts were wrong because the rule was incomplete, not because the state was lost or stale.

## What I changed and why

- **Fix in logic, not in routes.** `submit_answer()` now returns a new `PROBLEM_FINISHED` outcome and changes nothing when the problem is already solved or revealed. Putting the check in a route would repeat M4's mistake: the rule would again depend on the interface. Commit: *"M5: Fix answers being counted after a problem is finished"*.
- Flask shows `ALREADY FINISHED - This problem is done. That answer was not counted. Select Next problem.` `app.py` got a matching message so every outcome code has text.
- Added `test_answer_after_finished_is_not_counted` to `test_logic.py` so the rule is checked without any interface.
- **Result:** all 24 tests pass (logic and Flask). A run against the dev server (`python flask_app.py`) showed `CORRECT - Nice work.` and then `ALREADY FINISHED ...` for the second post.

## State/data boundary decision

This answers the M4 handoff question: where does `PracticeSession` live between requests?

- The `PracticeSession` stays on the **server**, in the same `InMemoryStore` from M4 (`web/state.py`).
- The browser cookie holds only a random key plus the last feedback message to display (`test_cookie_holds_only_key_and_display_state`).
- **Why not keep the attempts in the cookie:** a signed cookie can't be edited, but an older copy can be sent again. Sending back an old cookie would restore used attempts and break US-02.
- **Accepted limit:** a server restart clears all practice. The app sends the learner back to the start page instead of crashing (`test_lost_server_state_returns_to_start`). This is the deferred US-04 / FR-1 gap. The cookie key is per browser, not per learner, so it does **not** answer Open Question 3.

## Next action / open question

1. **Keyboard check (NFR-1, US-01 AC4):** the automated test only checks the page structure (labelled input, `autofocus`, `role="status"`, feedback placed before the form, no `tabindex`). Next step: run the app in Codespaces and complete one practice set using only the keyboard, recording the result here. The keyboard was fully usable; no problems found.
2. **Stakeholder question:** should a resent answer for a finished problem be silently ignored or shown as ALREADY FINISHED? I chose to show it so the learner knows why nothing changed (the same reasoning as the M4 invalid-input revision, from the E4 confusion). This needs confirmation, along with the still-unconfirmed attempt limit (3).

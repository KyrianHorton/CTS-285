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

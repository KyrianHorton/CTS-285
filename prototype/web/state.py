"""Data/state boundary for the Flask version.

Decision (answers the Module 4 handoff question):
- The PracticeSession object stays on the server, in the same
  InMemoryStore used by the text prototype.
- The browser cookie holds only a random key that points to it.

Why not put attempts in the cookie? A signed cookie cannot be edited,
but an older copy can be sent again. Replaying an old cookie would give
back used attempts, which breaks the attempt rule (US-02). Keeping the
counts on the server means only logic.py changes them.

Revision (Module 5 extension, US-04): the key cookie is now
persistent (session.permanent). Flask's default cookie is deleted when
the browser closes, which made saved practice unreachable even though
it was still on the server. See
docs/decisions/m5-feature-extension-decision.md.

Limits (accepted for this stage):
- State is lost when the server restarts. This is the deferred FR-1 /
  US-04 gap, not a bug.
- The key is per browser, not per learner. It is not learner identity,
  so Open Question 3 is still open.
"""

import secrets

from flask import current_app, session as cookie

from dataman import logic

SET_ID = "addition-1"
_KEY = "practice_key"
_FEEDBACK = "last_feedback"


def _store():
    return current_app.extensions["dataman_store"]


def start_practice():
    """Create a new PracticeSession and point this browser at it.
    Any earlier session for this browser is discarded (Start over)."""
    store = _store()
    old_key = cookie.get(_KEY)
    if old_key is not None:
        store.delete_session(old_key)
    practice = logic.start_session(SET_ID, store.get_practice_set(SET_ID))
    key = secrets.token_urlsafe(16)
    store.save_session(key, practice)
    cookie.permanent = True        # survive closing the browser (US-04)
    cookie[_KEY] = key
    clear_feedback()
    return practice


def load_practice():
    """Return this browser's PracticeSession, or None if there is none
    (never started, or the server restarted)."""
    key = cookie.get(_KEY)
    if key is None:
        return None
    return _store().load_session(key)


def saved_practice_lost():
    """True when this browser points at a session the server no longer
    has (server restarted). US-04 cannot be met across a restart until
    real persistence exists; the interface says so instead of hiding it."""
    key = cookie.get(_KEY)
    return key is not None and _store().load_session(key) is None


# --- Display state --------------------------------------------------
# The last feedback is interface state (which message to show after a
# redirect), not a business rule, so it can live in the cookie.

def save_feedback(feedback):
    cookie[_FEEDBACK] = {
        "outcome": feedback.outcome,
        "attempts_remaining": feedback.attempts_remaining,
        "correct_answer": feedback.correct_answer,
    }


def get_feedback():
    return cookie.get(_FEEDBACK)


def clear_feedback():
    cookie.pop(_FEEDBACK, None)

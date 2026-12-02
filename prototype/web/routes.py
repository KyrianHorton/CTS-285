"""Flask routes for the practice slice (US-01, US-02, US-03, US-04).

Routes read the request, call dataman.logic, and choose a page.
They never compare answers or change attempt counts.

Each POST redirects to a GET page (Post/Redirect/Get) so refreshing
the page does not send the answer again.
"""

from flask import Blueprint, redirect, render_template, request, url_for

from dataman import logic
from web import state

bp = Blueprint("practice", __name__)

# Same text labels as the Module 4 text interface (NFR-2): meaning
# never depends on color.
MESSAGES = {
    logic.CORRECT: "CORRECT - Nice work.",
    logic.INCORRECT_TRY_AGAIN: "INCORRECT - Try again. Attempts remaining: {remaining}",
    logic.INCORRECT_REVEALED: ("INCORRECT - No attempts remain. "
                               "The correct answer is {answer}."),
    logic.INVALID_INPUT: ("NOT A NUMBER - Please type a whole number. "
                          "This did not use an attempt. Attempts remaining: {remaining}"),
    logic.PROBLEM_FINISHED: ("ALREADY FINISHED - This problem is done. "
                             "That answer was not counted. Select Next problem."),
}


def _message(fb):
    if fb is None:
        return None
    return MESSAGES[fb["outcome"]].format(remaining=fb["attempts_remaining"],
                                          answer=fb["correct_answer"])


@bp.get("/")
def index():
    # US-04: a returning learner sees saved progress and chooses to
    # resume or start over. Reading it does not change any state.
    session = state.load_practice()
    resume = logic.resume_point(session) if session is not None else None
    return render_template("index.html", set_id=state.SET_ID, resume=resume,
                           lost=state.saved_practice_lost())


@bp.post("/start")
def start():
    state.start_practice()
    return redirect(url_for("practice.practice"))


@bp.get("/practice")
def practice():
    session = state.load_practice()
    if session is None:
        return redirect(url_for("practice.index"))
    if logic.is_set_finished(session):
        return redirect(url_for("practice.results"))

    problem = logic.current_problem(session)
    return render_template(
        "practice.html",
        problem=problem,
        number=session.current_index + 1,
        total=len(session.problems),
        remaining=logic.attempts_remaining(session),
        finished=session.states[problem.problem_id].finished,
        message=_message(state.get_feedback()),
    )


@bp.post("/answer")
def answer():
    session = state.load_practice()
    if session is None:
        return redirect(url_for("practice.index"))
    if not logic.is_set_finished(session):
        feedback = logic.submit_answer(session, request.form.get("answer", ""))
        state.save_feedback(feedback)
    return redirect(url_for("practice.practice"))


@bp.post("/next")
def next_problem():
    session = state.load_practice()
    if session is None:
        return redirect(url_for("practice.index"))
    logic.advance(session)          # logic ignores this if not finished
    state.clear_feedback()
    return redirect(url_for("practice.practice"))


@bp.get("/results")
def results():
    session = state.load_practice()
    if session is None:
        return redirect(url_for("practice.index"))
    try:
        summary = logic.get_results(session)
    except logic.SetNotFinishedError:      # US-03 AC3
        return redirect(url_for("practice.practice"))
    return render_template("results.html", results=summary)


@bp.get("/report")
def report():
    session = state.load_practice()
    message = None
    summary = None

    if session is None:
        message = "No practice session has been started."
    else:
        try:
            summary = logic.get_results(session)
        except logic.SetNotFinishedError:
            message = "Finish the practice set to view your results."

    return render_template("report.html",
                           results=summary,
                           message=message)

"""Flask interface layer for DataMan (Module 5).

- routes.py : request/response work only (read form, call logic, render)
- state.py  : where a PracticeSession lives between requests
- templates/: wording and page structure (NFR-1, NFR-2)

Business rules stay in dataman/logic.py. Problems and saved sessions
still come from dataman/store.py.
"""

import os
import secrets
from datetime import timedelta

from flask import Flask

from dataman.store import InMemoryStore


def create_app(store=None, secret_key=None):
    app = Flask(__name__)
    # The signed cookie only carries a random practice key and the last
    # feedback message. A new key each start is fine because the server
    # memory it points to is also lost on restart (US-04 is deferred).
    app.config["SECRET_KEY"] = (secret_key
                                or os.environ.get("DATAMAN_SECRET_KEY")
                                or secrets.token_hex(16))
    # US-04: the key cookie must outlast closing the browser, or saved
    # practice becomes unreachable. 7 days is a prototype value; no
    # evidence gives a number (same status as the attempt limit).
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)
    app.extensions["dataman_store"] = store or InMemoryStore()

    from web.routes import bp
    app.register_blueprint(bp)
    return app

"""Flask entry point for the DataMan practice slice (Module 5).

Run from the prototype folder (works in GitHub Codespaces):
    pip install -r requirements.txt
    python flask_app.py

Then open the forwarded port 5000.

This file only builds the app. Routes are in web/routes.py, the
state boundary is in web/state.py, and the practice rules are still
in dataman/logic.py (unchanged in role from Module 4).
"""

from web import create_app

app = create_app()

if __name__ == "__main__":
    # 0.0.0.0 so Codespaces can forward the port to the browser.
    app.run(host="0.0.0.0", port=5000)

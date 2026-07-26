"""Flask integration: capture a debug report on unhandled exceptions.

Run with:
    pip install flask
    flask --app examples.flask_example.app run

Then visit http://127.0.0.1:5000/boom to trigger a captured exception.
"""

from flask import Flask

from debugx import capture

app = Flask(__name__)


@app.errorhandler(Exception)
def handle_exception(exc: Exception):
    result = capture(exception=exc, output=["json"], output_directory="./crash_reports")
    return {"error": "internal_server_error", "report": str(result.files["json"])}, 500


@app.route("/boom")
def boom() -> str:
    raise RuntimeError("simulated failure for the debugx Flask example")


@app.route("/debug", methods=["POST"])
def debug_snapshot() -> dict:
    """On-demand snapshot endpoint. Protect this behind auth in production."""
    result = capture(output=["json"], output_directory="./on_demand_reports")
    return result.snapshot.summary


if __name__ == "__main__":
    app.run(debug=True)

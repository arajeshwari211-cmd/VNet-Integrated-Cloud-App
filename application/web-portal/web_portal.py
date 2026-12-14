"""Server-rendered student dashboard that accesses the private API."""

import os

import requests
from flask import Flask, render_template
from flask import request as flask_request

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY")

REQUEST_TIMEOUT_SECONDS = 4


def backend_url():
    """Return the configured backend base URL, if one is configured."""
    value = os.environ.get("BACKEND_PRIVATE_URL", "").strip().rstrip("/")
    return value or None


def check_backend():
    """Check backend health from the Flask server, never from browser code."""
    base_url = backend_url()
    if not base_url:
        return False, "Backend URL is not configured."

    try:
        response = requests.get(
            "{}/api/health".format(base_url),
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or payload.get("status") != "healthy":
            return False, "The backend responded but did not report healthy status."
        return True, "Private backend is reachable."
    except requests.RequestException:
        app.logger.exception("Private backend health check failed")
        return False, "Private backend is unavailable. Check the VNet connection and backend service."
    except ValueError:
        app.logger.exception("Private backend returned invalid health JSON")
        return False, "Private backend returned an invalid health response."


@app.route("/", methods=["GET", "POST"])
def dashboard():
    """Render the dashboard and optionally retrieve student details."""
    connected, connection_message = check_backend()
    student_details = None
    error_message = None

    if flask_request.method == "POST":
        base_url = backend_url()
        if not base_url:
            error_message = "Student details cannot be loaded because BACKEND_PRIVATE_URL is not configured."
        else:
            try:
                response = requests.get(
                    "{}/api/student".format(base_url),
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )
                response.raise_for_status()
                student_details = response.json()
                if not isinstance(student_details, dict):
                    student_details = None
                    error_message = "The backend returned student details in an unexpected format."
            except requests.RequestException:
                app.logger.exception("Private student API request failed")
                connected = False
                connection_message = "Private backend is unavailable."
                error_message = (
                    "Could not retrieve student details. Verify the backend is running "
                    "and reachable through the private network."
                )
            except ValueError:
                app.logger.exception("Private student API returned invalid JSON")
                error_message = "The backend returned an invalid response. Please try again later."

    return render_template(
        "student_dashboard.html",
        connected=connected,
        connection_message=connection_message,
        student=student_details,
        error_message=error_message,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)

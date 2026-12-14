"""Private student information API for the backend virtual machine."""

import os

from flask import Flask, jsonify

app = Flask(__name__)

STUDENT = {
    "name": "Alex Morgan",
    "student_id": "STU-2026-1042",
    "department": "Computer Engineering",
    "year": "Third Year",
    "project": "VNet-Integrated Cloud Application",
}


@app.get("/api/health")
def health():
    """Report that the private API is ready to receive requests."""
    return jsonify({"status": "healthy", "service": "private-student-api"}), 200


@app.get("/api/student")
def student():
    """Return sample student information as JSON."""
    return jsonify(STUDENT), 200


@app.errorhandler(404)
def not_found(_error):
    """Keep unknown API routes in the same JSON response format."""
    return jsonify({"error": "API route not found"}), 404


@app.errorhandler(500)
def internal_error(_error):
    """Return a generic JSON error without exposing server internals."""
    app.logger.exception("Unhandled private API error")
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    # Listen on VM network interfaces. NSG restricts access.
    from waitress import serve

    serve(app, host="0.0.0.0", port=port)
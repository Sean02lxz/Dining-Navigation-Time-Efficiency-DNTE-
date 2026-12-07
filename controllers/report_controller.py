import secrets
from flask import Blueprint, current_app, jsonify, request, session
from itsdangerous import BadData, URLSafeTimedSerializer
from models.services.user_report_service import ReportError, UserReportService


report_bp = Blueprint("reports", __name__)
service = UserReportService()


def signer():
    return URLSafeTimedSerializer(current_app.secret_key, salt="dnte-visit")


def attach_report_tokens(results):
    # Never allow simulated searches to produce real reports.
    if "searchTime" in request.args:
        return results

    if "report_sid" not in session:
        session["report_sid"] = secrets.token_urlsafe(24)

    for option in results["diningOptions"]:
        data = {
            "sid": session["report_sid"],
            "establishmentID": str(option["establishmentID"]),
            "name": str(option["name"]),
            "location": str(option["location"]),
            "estimatedWaitTime": float(option["estimatedWaitTime"]),
            "walkingTime": float(option["walkingTime"])
        }
        option["reportToken"] = signer().dumps(data)
    return results


def payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ReportError("Invalid report request.")
    return data


def visit_id(data):
    value = data.get("visitID")
    if not isinstance(value, str) or len(value) != 32:
        raise ReportError("Invalid visit ID.")
    return value


def require_session():
    sid = session.get("report_sid")
    if not sid:
        raise ReportError("Refresh your dining search first.", 403)
    return sid


@report_bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@report_bp.errorhandler(ReportError)
def report_error(error):
    return jsonify(error=str(error)), error.status


@report_bp.get("/api/visit")
def pending_visit():
    sid = session.get("report_sid")
    return jsonify(visit=service.pending(sid) if sid else None)


@report_bp.post("/api/visit")
def start_visit():
    sid = require_session()
    token = payload().get("token")
    if not isinstance(token, str) or len(token) > 4096:
        raise ReportError("Invalid selection. Refresh estimates.")
    try:
        option = signer().loads(token, max_age=600)
    except BadData:
        raise ReportError("Selection expired or invalid. Refresh estimates.", 409)
    if option["sid"] != sid:
        raise ReportError("Selection belongs to another session.", 403)
    return jsonify(visit=service.start(sid, option)), 201


@report_bp.delete("/api/visit")
def cancel_visit():
    service.cancel(require_session(), visit_id(payload()))
    return jsonify(message="Visit skipped.")


@report_bp.post("/api/report")
def submit_report():
    data = payload()
    service.submit(require_session(), visit_id(data), data.get("answer"))
    return jsonify(message="Thank you! Your feedback was recorded."), 201

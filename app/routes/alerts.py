from flask import Blueprint, jsonify, render_template

from app.agents.alert_detector import AlertDetectorAgent

alerts_bp = Blueprint("alerts", __name__)
_agent = AlertDetectorAgent()


@alerts_bp.route("/alerts")
def alerts_page():
    return render_template("alerts.html")


@alerts_bp.route("/api/alerts")
def get_alerts():
    return jsonify(_agent.get_alerts())


@alerts_bp.route("/api/alerts/stats")
def get_stats():
    return jsonify(_agent.get_stats())

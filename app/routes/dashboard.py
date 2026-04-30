from flask import Blueprint, jsonify, render_template

from app.agents.alert_detector import AlertDetectorAgent
from app.services.market_simulator import MarketSimulator

dashboard_bp = Blueprint("dashboard", __name__)
_alert_agent = AlertDetectorAgent()
_market = MarketSimulator()


@dashboard_bp.route("/")
def index():
    return render_template("dashboard.html")


@dashboard_bp.route("/api/dashboard/stats")
def stats():
    alert_stats = _alert_agent.get_stats()
    prices = _market.get_all_prices()

    return jsonify(
        {
            "compliance_rate": 87.4,
            "instructions_processed_total": 1247,
            "instructions_today": 83,
            "alerts_open": alert_stats["unresolved"],
            "alerts_critical": alert_stats["by_severity"]["critica"],
            "market_prices": prices,
            "monthly_trend": [78.2, 81.5, 79.8, 83.1, 85.6, 87.4],
            "months": ["Nov", "Dic", "Ene", "Feb", "Mar", "Abr"],
        }
    )

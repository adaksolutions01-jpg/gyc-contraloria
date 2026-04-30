from flask import Blueprint, jsonify, render_template, request

from app.agents.strategy_auditor import StrategyAuditorAgent
from app.models.investment import InvestmentStrategy
from app.services.market_simulator import MarketSimulator

audit_bp = Blueprint("audit", __name__)
_auditor = StrategyAuditorAgent()
_market = MarketSimulator()


@audit_bp.route("/audit")
def audit_page():
    return render_template("audit.html")


@audit_bp.route("/api/audit/strategy", methods=["POST"])
def audit_strategy():
    data = request.get_json(force=True) or {}
    try:
        strategy = InvestmentStrategy(
            strategy_id=data.get("strategy_id", "STR-001"),
            name=data.get("name", "Estrategia Sin Nombre"),
            instrument=data.get("instrument", "ACCIONES"),
            operation=data.get("operation", "COMPRA").upper(),
            entry_price=float(data.get("entry_price", 0)),
            stop_loss=float(data.get("stop_loss", 0)),
            take_profit=float(data.get("take_profit", 0)),
            allocation_pct=float(data.get("allocation_pct", 10)),
            risk_profile_target=data.get("risk_profile_target", "moderado"),
            horizon_days=int(data.get("horizon_days", 90)),
            rationale=data.get("rationale", ""),
        )
        return jsonify(_auditor.audit(strategy))
    except (ValueError, KeyError) as exc:
        return jsonify({"error": str(exc)}), 400


@audit_bp.route("/api/audit/market-price")
def market_price():
    instrument = request.args.get("instrument", "ACCIONES")
    history = _market.get_price_history(instrument, days=30)
    return jsonify(
        {
            "instrument": instrument,
            "current_price": _market.get_price(instrument),
            "base_price": _market.get_base_price(instrument),
            "history": history,
        }
    )

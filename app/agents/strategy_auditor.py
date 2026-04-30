"""
StrategyAuditorAgent — Agente de Auditoría de Estrategias de Inversión
Circular Única de Casas de Bolsa (CUCB) | CNBV 2024

Verifica estrategias de inversión en dos dimensiones:
  A. Métricas de mercado: precio vs. mercado simulado, stop-loss/take-profit,
     relación riesgo/beneficio (GBM + AMIB Mejores Prácticas).
  B. Cumplimiento CUCB: idoneidad del instrumento (Escala 1-7, Art. 176),
     concentración de portafolio (≤20%, Art. 226) y documentación requerida.
"""

import uuid
from datetime import datetime
from typing import Any, Dict

from app.models.investment import ClientProfile, InvestmentStrategy, RiskProfile
from app.services.cucb_compliance import check_compliance_cucb
from app.services.market_simulator import MarketSimulator

VERSION = "2.0"


class StrategyAuditorAgent:
    """
    Agente de contraloría que audita estrategias de inversión.

    Emite:
      - Análisis de mercado (precios simulados GBM)
      - Dictamen CUCB estructurado vía check_compliance_cucb()
      - Dictamen unificado con referencias legales CUCB / AMIB / LMV
    """

    PRICE_DEVIATION_THRESHOLD = 0.05   # 5 % máx. de desvío — Art. 228 CUCB
    MIN_RR_RATIO              = 1.5    # Relación riesgo/beneficio mínima — AMIB
    MIN_HORIZON_DERIVADOS     = 30     # días — Circular 4/2012 CNBV

    MAX_ALLOCATION: Dict[str, float] = {
        RiskProfile.CONSERVADOR:  0.20,
        RiskProfile.MODERADO:     0.40,
        RiskProfile.AGRESIVO:     0.60,
        RiskProfile.MUY_AGRESIVO: 0.80,
    }

    def __init__(self) -> None:
        self.market = MarketSimulator()

    def audit(self, strategy: InvestmentStrategy) -> Dict[str, Any]:
        market_violations:  list = []
        market_observations: list = []
        confidence_scores:  list = []

        market_price = self.market.get_price(strategy.instrument)
        deviation    = abs(strategy.entry_price - market_price) / market_price

        # ── A1: Precio de entrada vs. mercado ────────────────────────────────
        if deviation > self.PRICE_DEVIATION_THRESHOLD:
            market_violations.append(
                f"Precio de entrada ${strategy.entry_price:,.4f} desvía {deviation*100:.2f}% "
                f"del precio de mercado ${market_price:,.4f}. "
                f"Umbral máximo CUCB: {self.PRICE_DEVIATION_THRESHOLD*100:.0f}%. "
                f"Art. 228 CUCB — Ejecución en Mejores Condiciones."
            )
            confidence_scores.append(0.30)
        else:
            market_observations.append(
                f"Precio de entrada ${strategy.entry_price:,.4f} dentro del umbral del "
                f"{self.PRICE_DEVIATION_THRESHOLD*100:.0f}% "
                f"(desvío: {deviation*100:.2f}% vs. mercado ${market_price:,.4f})."
            )
            confidence_scores.append(0.95)

        # ── A2: Lógica de stop-loss / take-profit ────────────────────────────
        op = strategy.operation.upper()
        if op == "COMPRA":
            if strategy.stop_loss >= strategy.entry_price:
                market_violations.append(
                    "Stop-loss debe ser inferior al precio de entrada en posiciones largas."
                )
                confidence_scores.append(0.20)
            else:
                market_observations.append("Stop-loss configurado correctamente para posición larga.")
                confidence_scores.append(0.95)

            if strategy.take_profit <= strategy.entry_price:
                market_violations.append(
                    "Take-profit debe ser superior al precio de entrada en posiciones largas."
                )
                confidence_scores.append(0.20)
            else:
                market_observations.append("Take-profit configurado correctamente.")
                confidence_scores.append(0.95)
        else:
            if strategy.stop_loss <= strategy.entry_price:
                market_violations.append(
                    "Stop-loss debe ser superior al precio de entrada en posiciones cortas."
                )
                confidence_scores.append(0.20)
            else:
                market_observations.append("Stop-loss configurado correctamente para posición corta.")
                confidence_scores.append(0.95)

        # ── A3: Relación Riesgo / Beneficio ──────────────────────────────────
        risk   = abs(strategy.entry_price - strategy.stop_loss)
        reward = abs(strategy.take_profit - strategy.entry_price)
        rr_ratio = reward / risk if risk > 0 else 0.0

        if rr_ratio < self.MIN_RR_RATIO:
            market_violations.append(
                f"Relación riesgo/beneficio ({rr_ratio:.2f}x) inferior al mínimo recomendado "
                f"({self.MIN_RR_RATIO}x). Estándares AMIB — Sección III, Cap. 5."
            )
            confidence_scores.append(0.50)
        else:
            market_observations.append(f"Relación riesgo/beneficio adecuada: {rr_ratio:.2f}x.")
            confidence_scores.append(0.90)

        # ── A4: Horizonte mínimo para derivados ──────────────────────────────
        if str(strategy.instrument).upper() == "DERIVADOS":
            if strategy.horizon_days < self.MIN_HORIZON_DERIVADOS:
                market_violations.append(
                    f"Instrumentos derivados requieren horizonte mínimo de "
                    f"{self.MIN_HORIZON_DERIVADOS} días para clientes no institucionales. "
                    "Circular 4/2012 CNBV."
                )
                confidence_scores.append(0.30)
            else:
                market_observations.append(
                    f"Horizonte de {strategy.horizon_days} días cumple el mínimo "
                    f"de {self.MIN_HORIZON_DERIVADOS} días para derivados."
                )
                confidence_scores.append(0.90)

        # ── B: Verificación CUCB via check_compliance_cucb ───────────────────
        # Construimos un perfil sintético desde los parámetros de la estrategia
        synthetic_profile = _build_synthetic_profile(strategy)
        synthetic_instr = {
            "instruction_id":        strategy.strategy_id,
            "instrument":            str(strategy.instrument).upper(),
            "amount":                strategy.allocation_pct * 10_000,  # monto proxy
            "risk_disclosure_signed": getattr(strategy, "risk_disclosure_signed", False),
            "cost_disclosure_signed": getattr(strategy, "cost_disclosure_signed", False),
            "knowledge_test_signed":  getattr(strategy, "knowledge_test_signed", False),
            "advisor_id":             getattr(strategy, "advisor_id", ""),
        }
        cucb_dictamen = check_compliance_cucb(synthetic_instr, synthetic_profile)

        # Combinar scores de mercado con score CUCB
        confidence_scores.append(cucb_dictamen["confidence"] / 100)

        # ── Dictamen unificado ────────────────────────────────────────────────
        all_violations = market_violations + [
            c["detalle"] for c in cucb_dictamen["checks"] if c["resultado"] == "NO_CUMPLE"
        ]
        all_observations = market_observations + [
            c["detalle"] for c in cucb_dictamen["checks"] if c["resultado"] == "CUMPLE"
        ]

        status = "NO_CUMPLE" if all_violations else "CUMPLE"
        confidence = round(
            sum(confidence_scores) / len(confidence_scores) * 100, 1
        ) if confidence_scores else 85.0

        return {
            "audit_id":               f"AUD-{str(uuid.uuid4())[:6].upper()}",
            "timestamp":              datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "agent":                  f"StrategyAuditorAgent v{VERSION}",
            "strategy_id":            strategy.strategy_id,
            "strategy_name":          strategy.name,
            "instrument":             str(strategy.instrument).upper(),
            "operation":              strategy.operation,
            # Métricas de mercado
            "status":                 status,
            "confidence":             confidence,
            "market_price_reference": market_price,
            "price_deviation_pct":    round(deviation * 100, 2),
            "rr_ratio":               round(rr_ratio, 2),
            "violations_count":       len(all_violations),
            "violations":             all_violations,
            "observations":           all_observations,
            # Dictamen CUCB estructurado
            "cucb_dictamen":          cucb_dictamen,
            "cucb_status":            cucb_dictamen["status"],
            "cucb_infractions":       cucb_dictamen["infractions"],
            # Dictamen textual unificado
            "dictamen":               _build_unified_dictamen(
                status, cucb_dictamen, market_violations
            ),
            "legal_references": [
                "Circular Única de Casas de Bolsa (CUCB) — Arts. 176, 195, 226, 228",
                "Ley del Mercado de Valores — Arts. 171-178",
                "Estándares de Mejores Prácticas AMIB — Sección III",
                "Circular 4/2012 CNBV — Instrumentos Derivados",
            ],
        }


# ─────────────────────────────────────────────────────────────────────────────
#  HELPERS INTERNOS
# ─────────────────────────────────────────────────────────────────────────────

def _build_synthetic_profile(strategy: InvestmentStrategy) -> ClientProfile:
    """Construye un ClientProfile mínimo para alimentar check_compliance_cucb."""
    from app.models.investment import RiskProfile as RP
    try:
        profile_enum = RP(strategy.risk_profile_target)
    except ValueError:
        profile_enum = RP.MODERADO

    return ClientProfile(
        client_id="STRATEGY-PROFILE",
        name="Perfil Objetivo de la Estrategia",
        risk_profile=profile_enum,
        investment_horizon_months=max(1, strategy.horizon_days // 30),
        net_worth=1_000_000,
        annual_income=0,
        experience_years=5,
        portfolio_value=1_000_000,
    )


def _build_unified_dictamen(
    status: str,
    cucb: dict,
    market_violations: list,
) -> str:
    cucb_infractions = cucb.get("infractions", [])
    all_articles = " | ".join(sorted(set(i["articulo"] for i in cucb_infractions)))

    if status == "CUMPLE":
        return (
            "Con base en el análisis integral de la estrategia — incluyendo la verificación "
            "de precio de mercado (GBM simulado), configuración de stop-loss/take-profit, "
            "relación riesgo/beneficio y la evaluación CUCB de idoneidad (Art. 176), "
            "concentración (Art. 226) y documentación (Arts. 87, 195) — este Agente de "
            "Contraloría determina que la estrategia ES CONFORME con los lineamientos de la "
            "Circular Única de Casas de Bolsa. Se recomienda su aprobación sujeta a "
            "revisión final del Oficial de Cumplimiento designado."
        )
    mkt_part = (
        f" Se detectan {len(market_violations)} irregularidad(es) de mercado." if market_violations else ""
    )
    cucb_part = (
        f" Adicionalmente, el análisis CUCB identifica {len(cucb_infractions)} "
        f"infracción(es) normativa(s): {all_articles}."
        if cucb_infractions else ""
    )
    return (
        f"Este Agente de Contraloría determina que la estrategia PRESENTA INCUMPLIMIENTOS "
        f"que impiden su aprobación en el estado actual.{mkt_part}{cucb_part} "
        "La estrategia NO DEBE EJECUTARSE hasta subsanar todas las irregularidades "
        "documentadas y obtener revisión aprobatoria del Oficial de Cumplimiento. "
        "Ref: Circular Única de Casas de Bolsa, CNBV 2024."
    )

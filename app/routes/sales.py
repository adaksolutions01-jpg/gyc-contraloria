from flask import Blueprint, jsonify, render_template, request

from app.agents.sales_validator import SalesValidatorAgent
from app.models.investment import ClientProfile, RiskProfile
from app.services.cucb_compliance import check_compliance_cucb

sales_bp = Blueprint("sales", __name__)
_validator = SalesValidatorAgent()

# ─────────────────────────────────────────────────────────────────────────────
#  PERFILES DE CLIENTES REGISTRADOS
#  Incluyen portfolio_value (cartera administrada) para el check Art. 226 CUCB
# ─────────────────────────────────────────────────────────────────────────────
CLIENT_PROFILES = {
    "CLI-0001": ClientProfile(
        "CLI-0001", "María González Ruiz", RiskProfile.CONSERVADOR,
        36, 850_000, 120_000, 2, ["CETES", "BONOS"],
        portfolio_value=420_000,
    ),
    "CLI-0023": ClientProfile(
        "CLI-0023", "Roberto Mendoza Vega", RiskProfile.MODERADO,
        60, 2_500_000, 350_000, 8, ["CETES", "BONOS", "ACCIONES", "FIBRA"],
        portfolio_value=1_100_000,
    ),
    "CLI-0091": ClientProfile(
        "CLI-0091", "Alejandra Torres Luna", RiskProfile.CONSERVADOR,
        24, 500_000, 85_000, 1, ["CETES"],
        portfolio_value=180_000,
    ),
    "CLI-0145": ClientProfile(
        "CLI-0145", "Carlos Reyes Moreno", RiskProfile.AGRESIVO,
        120, 5_000_000, 800_000, 15, ["CETES", "BONOS", "ACCIONES", "FIBRA", "DERIVADOS"],
        portfolio_value=3_200_000,
    ),
    "CLI-0178": ClientProfile(
        "CLI-0178", "Laura Sánchez Pérez", RiskProfile.MODERADO,
        48, 1_200_000, 200_000, 5, ["CETES", "BONOS", "ACCIONES"],
        portfolio_value=750_000,
    ),
}

# ─────────────────────────────────────────────────────────────────────────────
#  BATCH DE INSTRUCCIONES DE EJEMPLO
#  Incluye cost_disclosure_signed, knowledge_test_signed, advisor_id
#  para demostrar todos los checks de documentación CUCB
# ─────────────────────────────────────────────────────────────────────────────
SAMPLE_BATCH = [
    {
        "instruction_id":         "INS-001",
        "client_id":              "CLI-0001",
        "instrument":             "CETES",
        "amount":                 50_000,
        "operation":              "COMPRA",
        "risk_disclosure_signed": True,
        "cost_disclosure_signed": True,
        "knowledge_test_signed":  False,   # no aplica para CETES (nivel 1)
        "advisor_id":             "ADV-101",
    },
    {
        "instruction_id":         "INS-002",
        "client_id":              "CLI-0023",
        "instrument":             "ACCIONES",
        "amount":                 150_000,
        "operation":              "COMPRA",
        "risk_disclosure_signed": True,
        "cost_disclosure_signed": True,
        "knowledge_test_signed":  True,    # ACCIONES = nivel 6, producto complejo
        "advisor_id":             "ADV-102",
    },
    {
        # Caso: perfil inadecuado + sin documentación compleja
        "instruction_id":         "INS-003",
        "client_id":              "CLI-0091",
        "instrument":             "DERIVADOS",
        "amount":                 200_000,
        "operation":              "COMPRA",
        "risk_disclosure_signed": False,   # falta → INF-087
        "cost_disclosure_signed": False,   # falta → INF-195
        "knowledge_test_signed":  False,   # falta → INF-210
        "advisor_id":             "ADV-112",
    },
    {
        # Caso: concentración excesiva (2.5M / 3.2M cartera = 78%)
        "instruction_id":         "INS-004",
        "client_id":              "CLI-0145",
        "instrument":             "FIBRA",
        "amount":                 2_500_000,
        "operation":              "COMPRA",
        "risk_disclosure_signed": True,
        "cost_disclosure_signed": True,
        "knowledge_test_signed":  False,   # FIBRA nivel 5, no requiere
        "advisor_id":             "ADV-203",
    },
    {
        # Caso: cliente inexistente → INF-130
        "instruction_id":         "INS-005",
        "client_id":              "CLI-9999",
        "instrument":             "BONOS",
        "amount":                 100_000,
        "operation":              "COMPRA",
        "risk_disclosure_signed": True,
        "cost_disclosure_signed": True,
        "knowledge_test_signed":  False,
        "advisor_id":             "ADV-055",
    },
    {
        # Caso: sin revelación de costos en EUROBONOS (nivel 4)
        "instruction_id":         "INS-006",
        "client_id":              "CLI-0178",
        "instrument":             "EUROBONOS",
        "amount":                 80_000,
        "operation":              "COMPRA",
        "risk_disclosure_signed": True,
        "cost_disclosure_signed": False,   # falta → INF-195
        "knowledge_test_signed":  False,
        "advisor_id":             "ADV-087",
    },
]


RISK_SCALE = {"CETES": 1, "BONOS": 2, "FONDOS": 3, "EUROBONOS": 4, "FIBRA": 5, "ACCIONES": 6, "DERIVADOS": 7}
PROFILE_MAX = {"conservador": 3, "moderado": 5, "agresivo": 6, "muy_agresivo": 7}

# Posición actual de cartera por cliente (instrumento → % y monto MXN)
CLIENT_POSITIONS = {
    "CLI-0001": [  # María González — CONSERVADOR (máx nivel 3)
        {"instrument": "CETES",    "pct": 55, "monto": 231_000},
        {"instrument": "BONOS",    "pct": 30, "monto": 126_000},
        {"instrument": "ACCIONES", "pct": 15, "monto":  63_000},   # ⚠ nivel 6 > máx 3
    ],
    "CLI-0023": [  # Roberto Mendoza — MODERADO (máx nivel 5)
        {"instrument": "CETES",    "pct": 20, "monto": 220_000},
        {"instrument": "BONOS",    "pct": 30, "monto": 330_000},
        {"instrument": "FIBRA",    "pct": 30, "monto": 330_000},
        {"instrument": "ACCIONES", "pct": 20, "monto": 220_000},   # ⚠ nivel 6 > máx 5
    ],
    "CLI-0091": [  # Alejandra Torres — CONSERVADOR (máx nivel 3)
        {"instrument": "CETES",  "pct": 60, "monto": 108_000},
        {"instrument": "BONOS",  "pct": 25, "monto":  45_000},
        {"instrument": "FONDOS", "pct": 15, "monto":  27_000},
    ],
    "CLI-0145": [  # Carlos Reyes — AGRESIVO (máx nivel 6)
        {"instrument": "ACCIONES",  "pct": 40, "monto": 1_280_000},
        {"instrument": "FIBRA",     "pct": 25, "monto":   800_000},
        {"instrument": "DERIVADOS", "pct": 20, "monto":   640_000},  # ⚠ nivel 7 > máx 6
        {"instrument": "BONOS",     "pct": 15, "monto":   480_000},
    ],
    "CLI-0178": [  # Laura Sánchez — MODERADO (máx nivel 5)
        {"instrument": "CETES",    "pct": 30, "monto": 225_000},
        {"instrument": "BONOS",    "pct": 35, "monto": 262_500},
        {"instrument": "FIBRA",    "pct": 25, "monto": 187_500},
        {"instrument": "ACCIONES", "pct": 10, "monto":  75_000},    # ⚠ nivel 6 > máx 5
    ],
}


@sales_bp.route("/sales")
def sales_page():
    return render_template("sales.html")


@sales_bp.route("/api/sales/validate", methods=["POST"])
def validate():
    data         = request.get_json(force=True) or {}
    instructions = data.get("instructions", SAMPLE_BATCH)
    return jsonify(_validator.validate_batch(instructions, CLIENT_PROFILES))


@sales_bp.route("/api/sales/sample-batch")
def sample_batch():
    return jsonify(SAMPLE_BATCH)


@sales_bp.route("/api/sales/clients")
def clients():
    return jsonify({
        cid: {
            "client_id":             p.client_id,
            "name":                  p.name,
            "risk_profile":          p.risk_profile.value,
            "net_worth":             p.net_worth,
            "portfolio_value":       p.portfolio_value,
            "annual_income":         p.annual_income,
            "experience_years":      p.experience_years,
            "authorized_instruments": p.authorized_instruments,
        }
        for cid, p in CLIENT_PROFILES.items()
    })


# ─────────────────────────────────────────────────────────────────────────────
#  ENDPOINT DIRECTO DE CUMPLIMIENTO CUCB
#  Permite consultar check_compliance_cucb() de manera aislada
# ─────────────────────────────────────────────────────────────────────────────
@sales_bp.route("/api/cucb/check", methods=["POST"])
def cucb_check():
    """
    Ejecuta check_compliance_cucb() directamente sobre una instrucción y
    cliente dados, devolviendo el Dictamen de Auditoría completo.

    Body JSON:
      {
        "instruction": { ...campos de instrucción... },
        "client_id": "CLI-0001"        // opcional, usa perfil registrado
        "client_profile": {            // o bien un perfil ad-hoc
          "risk_profile": "moderado",
          "portfolio_value": 500000,
          ...
        }
      }
    """
    data        = request.get_json(force=True) or {}
    instruction = data.get("instruction", {})
    client_id   = data.get("client_id", "")

    if client_id and client_id in CLIENT_PROFILES:
        profile = CLIENT_PROFILES[client_id]
    elif data.get("client_profile"):
        profile = _build_ad_hoc_profile(data["client_profile"])
    else:
        return jsonify({"error": "Proporcionar 'client_id' registrado o 'client_profile' ad-hoc."}), 400

    dictamen = check_compliance_cucb(instruction, profile)
    return jsonify(dictamen)


@sales_bp.route("/api/sales/idoneidad")
def idoneidad():
    results = []
    for cid, profile in CLIENT_PROFILES.items():
        positions = CLIENT_POSITIONS.get(cid, [])
        max_level = PROFILE_MAX.get(profile.risk_profile.value, 3)

        checked = []
        for pos in positions:
            level = RISK_SCALE.get(pos["instrument"], 0)
            aligned = level <= max_level
            checked.append({**pos, "level": level, "max_allowed": max_level, "aligned": aligned})

        breaches = [p for p in checked if not p["aligned"]]
        results.append({
            "client_id":       profile.client_id,
            "name":            profile.name,
            "risk_profile":    profile.risk_profile.value,
            "max_level":       max_level,
            "portfolio_value": profile.portfolio_value,
            "positions":       checked,
            "is_aligned":      len(breaches) == 0,
            "n_breaches":      len(breaches),
            "pct_misaligned":  round(sum(p["pct"] for p in breaches)),
        })

    aligned_n = sum(1 for r in results if r["is_aligned"])
    return jsonify({
        "total_clients": len(results),
        "aligned":       aligned_n,
        "misaligned":    len(results) - aligned_n,
        "pct_aligned":   round(aligned_n / len(results) * 100) if results else 0,
        "articulo":      "Art. 176 CUCB — Idoneidad del Instrumento",
        "clients":       results,
    })


def _build_ad_hoc_profile(raw: dict) -> ClientProfile:
    from app.models.investment import RiskProfile as RP
    try:
        profile_enum = RP(raw.get("risk_profile", "conservador"))
    except ValueError:
        profile_enum = RP.CONSERVADOR

    return ClientProfile(
        client_id="AD-HOC",
        name=raw.get("name", "Cliente Ad-Hoc"),
        risk_profile=profile_enum,
        investment_horizon_months=int(raw.get("investment_horizon_months", 12)),
        net_worth=float(raw.get("net_worth", 0)),
        annual_income=float(raw.get("annual_income", 0)),
        experience_years=int(raw.get("experience_years", 0)),
        portfolio_value=float(raw.get("portfolio_value", 0)),
    )

import re
import unicodedata
from flask import Blueprint, jsonify, render_template, request

from app.models.investment import ClientProfile, RiskProfile
from app.services.cucb_compliance import check_compliance_cucb

testing_bp = Blueprint("testing", __name__)

FAKE_CLIENTS: dict[str, ClientProfile] = {
    "conservador": ClientProfile(
        "TST-001", "Ana Martínez López", RiskProfile.CONSERVADOR,
        24, 500_000, 80_000, 2, ["CETES", "BONOS"],
        portfolio_value=200_000,
    ),
    "moderado": ClientProfile(
        "TST-002", "Miguel Fernández García", RiskProfile.MODERADO,
        60, 1_500_000, 250_000, 7, ["CETES", "BONOS", "ACCIONES", "FIBRA"],
        portfolio_value=800_000,
    ),
    "agresivo": ClientProfile(
        "TST-003", "Diana Ruiz Soto", RiskProfile.AGRESIVO,
        120, 4_000_000, 600_000, 15,
        ["CETES", "BONOS", "ACCIONES", "FIBRA", "DERIVADOS"],
        portfolio_value=2_500_000,
    ),
    "muy_agresivo": ClientProfile(
        "TST-004", "Rodrigo Castillo Vera", RiskProfile.MUY_AGRESIVO,
        180, 8_000_000, 1_200_000, 25,
        ["CETES", "BONOS", "ACCIONES", "FIBRA", "DERIVADOS"],
        portfolio_value=5_000_000,
    ),
}

# Keywords checked in order — more specific first
_INSTRUMENT_KW: dict[str, list[str]] = {
    "DERIVADOS":  ["derivados", " derivado ", "opciones sobre", "futuros sobre", "warrant", "swap", "forward"],
    "ACCIONES":   ["acciones", "renta variable", "equity", "bolsa de valores", "bmv", "titulos accionarios"],
    "FIBRA":      ["fibra", "bienes raices", "fideicomiso inmobiliario", "reit"],
    "EUROBONOS":  ["eurobonos", "eurobono", "eurobond", "bono europeo"],
    "FONDOS":     ["fondo de inversion", "fondos de inversion", "fondo de deuda", " fci "],
    "BONOS":      ["bono gubernamental", "bonos gubernamentales", "papel gubernamental", "udibono"],
    "CETES":      ["cetes", "cete ", "certificado de tesoreria", "certificados del gobierno"],
}

_PROFILE_KW: dict[str, list[str]] = {
    "muy_agresivo": ["muy agresivo", "muy agresiva", "riesgo muy alto", "ultra agresivo", "especulador"],
    "agresivo":     ["agresivo", "agresiva", "perfil agresivo", "alto riesgo"],
    "moderado":     ["moderado", "moderada", "riesgo moderado", "equilibrado", "balanceado", "mixto"],
    "conservador":  ["conservador", "conservadora", "bajo riesgo", "sin riesgo", "perfil bajo"],
}

_OP_KW: dict[str, list[str]] = {
    "VENTA":  ["venta", "vender", "liquidar", "cerrar posicion", "desinvertir"],
    "COMPRA": ["compra", "comprar", "adquirir", "adquisicion", "instruccion de compra", "invertir en"],
}

# Positive doc keywords — kept unambiguous (do NOT include phrases that
# commonly appear after "sin ..." in the same sentence)
_DOC_POSITIVE: dict[str, list[str]] = {
    "risk":      ["riesgos: firmada", "riesgos: firmado",
                  "firma de revelacion de riesgos confirmada",
                  "documento de riesgos: firmado",
                  "acepta riesgos confirmado"],
    "cost":      ["costos firmados", "comisiones firmadas",
                  "costos: firmado", "costos: firmada",
                  "documento de costos firmado"],
    "knowledge": ["test aprobado", "evaluacion aprobada",
                  "prueba de conocimiento: aprobada",
                  "conocimiento: aprobado", "idoneidad aprobada"],
}

# Explicit per-doc negatives override any positive match
_DOC_NEGATIVE_RISK  = ["sin firma de riesgos", "sin revelacion de riesgos",
                        "no firmo riesgos", "falta firma de riesgos",
                        "sin firma", "no firmo", "falta firma", "pendiente firma"]
_DOC_NEGATIVE_COST  = ["sin costos firmados", "sin revelacion de costos",
                        "costos no firmados", "falta revelacion de costos",
                        "sin documentos", "sin documentacion"]
_DOC_NEGATIVE_KNOW  = ["sin prueba de conocimiento", "sin evaluacion",
                        "sin test de conocimiento", "sin prueba",
                        "sin documentos", "sin documentacion"]


def _norm(s: str) -> str:
    """Lowercase + remove diacritics for accent-insensitive matching."""
    return ''.join(
        c for c in unicodedata.normalize('NFD', s.lower())
        if unicodedata.category(c) != 'Mn'
    )


def _has(text_norm: str, kws: list[str]) -> bool:
    return any(_norm(k) in text_norm for k in kws)


def _extract_instrument(text_norm: str) -> str:
    for instr, kws in _INSTRUMENT_KW.items():
        if _has(text_norm, kws):
            return instr
    return "CETES"


def _extract_profile(text_norm: str) -> str:
    for prof, kws in _PROFILE_KW.items():
        if _has(text_norm, kws):
            return prof
    return "moderado"


def _extract_operation(text_norm: str) -> str:
    for op, kws in _OP_KW.items():
        if _has(text_norm, kws):
            return op
    return "COMPRA"


def _extract_amount(text: str) -> float:
    patterns = [
        # Priority 1: explicit "monto" label (colon or space variant)
        (r'monto\s*:\s*\$?\s*([\d,]+(?:\.\d+)?)',           1),
        (r'monto\s+(?:de\s+)?\$?\s*([\d,]+(?:\.\d+)?)',     1),
        # Priority 2: millions
        (r'([\d,]+(?:\.\d+)?)\s*millones?\s*(?:de\s+)?(?:pesos|mxn)?', 1_000_000),
        (r'\$\s*([\d,]+(?:\.\d+)?)\s*millones?',             1_000_000),
        # Priority 3: explicit thousands
        (r'([\d,]+(?:\.\d+)?)\s*mil\s*pesos',                1_000),
        (r'\$\s*([\d,]+(?:\.\d+)?)\s*mil\b',                 1_000),
        # Priority 4: "$X pesos" (more specific than bare $)
        (r'\$\s*([\d,]+(?:\.\d+)?)\s*pesos',                 1),
        # Priority 5: "por $X"
        (r'por\s+\$?\s*([\d,]+(?:\.\d+)?)',                  1),
    ]
    for pattern, mult in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return float(m.group(1).replace(',', '')) * mult
    return 0.0


@testing_bp.route("/testing")
def testing_page():
    return render_template("testing.html")


@testing_bp.route("/api/testing/analyze", methods=["POST"])
def analyze():
    data = request.get_json(force=True) or {}
    text = data.get("text", "").strip()
    if not text:
        return jsonify({"error": "Texto vacío"}), 400

    tn = _norm(text)  # accent-normalized, lowercase

    instrument  = _extract_instrument(tn)
    profile_key = _extract_profile(tn)
    operation   = _extract_operation(tn)
    amount      = _extract_amount(text)
    client      = FAKE_CLIENTS[profile_key]

    if amount == 0.0:
        amount = client.portfolio_value * 0.15

    # Doc checks: positive match AND no specific negative override
    risk_ok  = _has(tn, _DOC_POSITIVE["risk"])      and not _has(tn, _DOC_NEGATIVE_RISK)
    cost_ok  = _has(tn, _DOC_POSITIVE["cost"])      and not _has(tn, _DOC_NEGATIVE_COST)
    know_ok  = _has(tn, _DOC_POSITIVE["knowledge"]) and not _has(tn, _DOC_NEGATIVE_KNOW)

    instruction = {
        "instruction_id":         f"TST-{abs(hash(text)) % 100_000:05d}",
        "instrument":             instrument,
        "amount":                 amount,
        "operation":              operation,
        "advisor_id":             "ADV-DEMO",
        "risk_disclosure_signed": risk_ok,
        "cost_disclosure_signed": cost_ok,
        "knowledge_test_signed":  know_ok,
    }

    dictamen = check_compliance_cucb(instruction, client)

    _sev_w = {"grave": 30, "moderada": 20, "leve": 10}
    risk_score = min(100, sum(
        _sev_w.get(i.get("severidad", "leve"), 10)
        for i in dictamen.get("infractions", [])
    ))

    return jsonify({
        "dictamen":   dictamen,
        "risk_score": risk_score,
        "entities_detected": {
            "instrumento": instrument,
            "perfil":      profile_key,
            "operacion":   operation,
            "monto":       amount,
            "docs":        {"riesgos": risk_ok, "costos": cost_ok, "conocimiento": know_ok},
        },
        "client_matched": {
            "client_id":       client.client_id,
            "name":            client.name,
            "risk_profile":    client.risk_profile.value,
            "portfolio_value": client.portfolio_value,
        },
    })

"""
Motor de Cumplimiento — Circular Única de Casas de Bolsa (CUCB)
Comisión Nacional Bancaria y de Valores (CNBV) | Versión 2024

Implementa `check_compliance_cucb(instruccion, perfil_cliente)` con tres
verificaciones estructurales:
  1. Idoneidad del instrumento (Escala 1-7, Art. 176 CUCB)
  2. Concentración de portafolio (≤ 20% de la cartera total, Art. 226 CUCB)
  3. Documentación obligatoria (Aceptación de Riesgos, Costos, Prueba de
     Conocimiento para productos complejos: Arts. 87, 195, 210 CUCB)

Cada infracción detectada es referenciada con artículo, severidad, consecuencia
jurídica y medida correctiva, replicando el estándar de un Dictamen de Auditoría
de Contraloría interno.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


# ─────────────────────────────────────────────────────────────────────────────
#  ESCALA DE RIESGO DE INSTRUMENTOS (1-7)
#  Metodología CNBV — CUCB Anexo 15 / Tabla de Clasificación de Instrumentos
# ─────────────────────────────────────────────────────────────────────────────

INSTRUMENT_RISK_SCALE: Dict[str, int] = {
    "CETES":      1,  # Certificados de la Tesorería < 1 año — riesgo mínimo
    "BONOS":      2,  # Bondes / UDIBONOS — deuda gubernamental mediano plazo
    "FONDOS":     3,  # Fondos de inversión en deuda — diversificación básica
    "EUROBONOS":  4,  # Deuda internacional — riesgo cambiario y soberano
    "FIBRA":      5,  # Bienes raíces bursátiles — liquidez limitada, plusvalía
    "ACCIONES":   6,  # Renta variable doméstica — alta volatilidad
    "DERIVADOS":  7,  # Futuros / Opciones — apalancamiento, pérdida ilimitada
}

INSTRUMENT_FULL_NAMES: Dict[str, str] = {
    "CETES":      "Certificados de la Tesorería de la Federación",
    "BONOS":      "Bonos de Desarrollo del Gobierno Federal (BONDES / UDIBONOS)",
    "FONDOS":     "Fondos de Inversión en Instrumentos de Deuda",
    "EUROBONOS":  "Eurobonos / Deuda Internacional Soberana o Corporativa",
    "FIBRA":      "Fideicomisos de Infraestructura y Bienes Raíces (FIBRA)",
    "ACCIONES":   "Acciones de Renta Variable en Mercados Organizados",
    "DERIVADOS":  "Instrumentos Financieros Derivados (Futuros, Opciones, Warrants)",
}

# ─────────────────────────────────────────────────────────────────────────────
#  ESCALA MÁXIMA PERMITIDA POR PERFIL DE RIESGO DEL CLIENTE
#  Art. 176 CUCB — Evaluación de idoneidad y conveniencia
# ─────────────────────────────────────────────────────────────────────────────

CLIENT_MAX_RISK_SCALE: Dict[str, int] = {
    "conservador":  3,  # Hasta Fondos de deuda
    "moderado":     5,  # Hasta FIBRA / productos mixtos
    "agresivo":     6,  # Hasta Acciones
    "muy_agresivo": 7,  # Todos los instrumentos, incluidos Derivados
}

CLIENT_PROFILE_LABELS: Dict[str, str] = {
    "conservador":  "Conservador — Escala máx. 3/7 (Fondos de deuda)",
    "moderado":     "Moderado — Escala máx. 5/7 (FIBRA / Fondos mixtos)",
    "agresivo":     "Agresivo — Escala máx. 6/7 (Acciones)",
    "muy_agresivo": "Muy Agresivo — Escala máx. 7/7 (Derivados incluidos)",
}

# ─────────────────────────────────────────────────────────────────────────────
#  REQUISITOS DOCUMENTALES POR NIVEL DE RIESGO
#  Umbrales de activación para cada tipo de documento
# ─────────────────────────────────────────────────────────────────────────────

LEVEL_REQUIRES_RISK_DISCLOSURE: frozenset = frozenset(range(1, 8))   # todos (1-7)
LEVEL_REQUIRES_COST_DISCLOSURE: frozenset = frozenset(range(3, 8))   # nivel ≥ 3
LEVEL_REQUIRES_KNOWLEDGE_TEST:  frozenset = frozenset(range(6, 8))   # nivel ≥ 6 (complejo)

COMPLEX_PRODUCTS: frozenset = frozenset({"ACCIONES", "DERIVADOS"})

MAX_CONCENTRATION = 0.20  # 20 % de la cartera total — Art. 226 CUCB


# ─────────────────────────────────────────────────────────────────────────────
#  ARTÍCULOS CUCB CITABLES
# ─────────────────────────────────────────────────────────────────────────────

class Art:
    """Identificadores canónicos de artículos CUCB para citas legales."""
    A87  = "Art. 87 CUCB"    # Información al cliente inversionista
    A130 = "Art. 130 CUCB"   # Contratos de intermediación
    A176 = "Art. 176 CUCB"   # Evaluación de idoneidad y conveniencia
    A190 = "Art. 190 CUCB"   # Información sobre instrumentos financieros
    A195 = "Art. 195 CUCB"   # Revelación de costos, cargos y gastos
    A196 = "Art. 196 CUCB"   # Registro y conservación de órdenes
    A210 = "Art. 210 CUCB"   # Evaluación de conveniencia — productos complejos
    A226 = "Art. 226 CUCB"   # Reglas generales de conducta
    A228 = "Art. 228 CUCB"   # Ejecución en mejores condiciones
    A299 = "Art. 299 CUCB"   # Prácticas desleales de intermediación


# ─────────────────────────────────────────────────────────────────────────────
#  DATACLASSES INTERNOS
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class _Check:
    nombre: str
    articulo: str
    descripcion_articulo: str
    resultado: str                      # "CUMPLE" | "NO_CUMPLE" | "ADVERTENCIA"
    detalle: str
    datos: Dict[str, Any] = field(default_factory=dict)


@dataclass
class _Infraction:
    codigo: str
    articulo: str
    descripcion: str
    severidad: str                      # "grave" | "moderada" | "leve"
    consecuencia: str
    correccion: str


# ─────────────────────────────────────────────────────────────────────────────
#  FUNCIÓN PRINCIPAL PÚBLICA
# ─────────────────────────────────────────────────────────────────────────────

def check_compliance_cucb(
    instruccion: dict,
    perfil_cliente: Any,
) -> Dict[str, Any]:
    """
    Verifica el cumplimiento de una instrucción de inversión contra la CUCB.

    Parameters
    ----------
    instruccion : dict
        Datos de la instrucción. Campos relevantes:
          - instrument           str   (CETES, BONOS, ACCIONES, etc.)
          - amount               float (MXN)
          - risk_disclosure_signed    bool
          - cost_disclosure_signed    bool  (opcional, default False)
          - knowledge_test_signed     bool  (opcional, default False)
          - advisor_id           str   (opcional)
          - instruction_id       str   (opcional)
    perfil_cliente : ClientProfile
        Objeto con atributos: client_id, name, risk_profile, net_worth,
        portfolio_value (opcional).

    Returns
    -------
    dict
        Dictamen estructurado con: status, confidence, checks[], infractions[],
        texto_dictamen, marco_normativo.
    """
    checks: List[_Check] = []
    infractions: List[_Infraction] = []
    confidence_factors: List[float] = []

    # ── Extraer campos de la instrucción ──────────────────────────────────────
    instrument        = str(instruccion.get("instrument", "")).upper()
    amount            = float(instruccion.get("amount", 0))
    risk_disclosure   = bool(instruccion.get("risk_disclosure_signed", False))
    cost_disclosure   = bool(instruccion.get("cost_disclosure_signed", False))
    knowledge_test    = bool(instruccion.get("knowledge_test_signed", False))
    advisor_id        = instruccion.get("advisor_id", "")
    instruction_id    = instruccion.get("instruction_id", "")

    # ── Extraer datos del perfil ──────────────────────────────────────────────
    portfolio_value = float(getattr(perfil_cliente, "portfolio_value", 0) or 0)
    if portfolio_value <= 0:
        portfolio_value = float(getattr(perfil_cliente, "net_worth", 0) or 0)

    raw_profile = getattr(perfil_cliente, "risk_profile", "conservador")
    client_profile: str = raw_profile.value if hasattr(raw_profile, "value") else str(raw_profile)

    instrument_risk: Optional[int] = INSTRUMENT_RISK_SCALE.get(instrument)
    client_max_risk: int = CLIENT_MAX_RISK_SCALE.get(client_profile, 3)

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 1 — IDONEIDAD DEL INSTRUMENTO (ESCALA 1-7)
    # Art. 176 CUCB — Evaluación de idoneidad y conveniencia
    # ══════════════════════════════════════════════════════════════════════════
    if instrument_risk is None:
        checks.append(_Check(
            nombre="Idoneidad del Instrumento — Escala 1-7",
            articulo=Art.A176,
            descripcion_articulo="Evaluación de idoneidad y conveniencia del servicio de inversión",
            resultado="NO_CUMPLE",
            detalle=(
                f"El instrumento '{instrument}' no se encuentra registrado en el catálogo "
                "oficial de instrumentos financieros autorizados por la CNBV. "
                "La operación no puede ser procesada."
            ),
            datos={
                "instrument": instrument,
                "catalogo_autorizado": sorted(INSTRUMENT_RISK_SCALE.keys()),
            },
        ))
        infractions.append(_Infraction(
            codigo="INF-176-001",
            articulo=Art.A176,
            descripcion=(
                f"Infracción al {Art.A176}: instrumento '{instrument}' fuera del catálogo oficial "
                "de instrumentos autorizados para intermediación bursátil."
            ),
            severidad="grave",
            consecuencia=(
                "Suspensión inmediata de la operación. Posible sanción administrativa "
                "CNBV conforme a LMV Arts. 392-393."
            ),
            correccion=(
                "Verificar el catálogo vigente de instrumentos autorizados y reemplazar "
                "la instrucción con un instrumento registrado."
            ),
        ))
        confidence_factors.append(0.10)

    elif instrument_risk > client_max_risk:
        instr_name   = INSTRUMENT_FULL_NAMES.get(instrument, instrument)
        profile_label = CLIENT_PROFILE_LABELS.get(client_profile, client_profile)
        checks.append(_Check(
            nombre="Idoneidad del Instrumento — Escala 1-7",
            articulo=Art.A176,
            descripcion_articulo="Evaluación de idoneidad y conveniencia del servicio de inversión",
            resultado="NO_CUMPLE",
            detalle=(
                f"Instrumento '{instr_name}' tiene nivel de riesgo {instrument_risk}/7. "
                f"El perfil '{profile_label}' admite un máximo de {client_max_risk}/7. "
                f"Brecha de {instrument_risk - client_max_risk} nivel(es). "
                "La intermediaria NO PUEDE ofrecer este instrumento sin actualizar el perfil del cliente."
            ),
            datos={
                "instrument":           instrument,
                "riesgo_instrumento":   instrument_risk,
                "riesgo_maximo_perfil": client_max_risk,
                "perfil_cliente":       client_profile,
                "brecha_niveles":       instrument_risk - client_max_risk,
                "escala_referencia": {
                    k: v for k, v in INSTRUMENT_RISK_SCALE.items()
                },
            },
        ))
        infractions.append(_Infraction(
            codigo="INF-176-002",
            articulo=Art.A176,
            descripcion=(
                f"Infracción al {Art.A176}: comercialización de '{instrument}' "
                f"(nivel {instrument_risk}/7) a cliente con perfil '{client_profile}' "
                f"(máximo permitido: {client_max_risk}/7). "
                "Incumplimiento de la obligación de idoneidad y conveniencia."
            ),
            severidad="grave",
            consecuencia=(
                "Operación nula de pleno derecho. La Casa de Bolsa asume "
                "responsabilidad patrimonial ilimitada por pérdidas del cliente. "
                "Multa CNBV de hasta 100,000 UDIS por operación (LMV Art. 392)."
            ),
            correccion=(
                f"Opción A: Actualizar el perfil del cliente mediante nueva evaluación "
                f"de idoneidad hasta el nivel requerido para '{instrument}'. "
                f"Opción B: Sustituir el instrumento por uno con nivel de riesgo "
                f"≤ {client_max_risk}/7 (p. ej. {_suggest_instrument(client_max_risk)})."
            ),
        ))
        confidence_factors.append(0.15)

    else:
        profile_label = CLIENT_PROFILE_LABELS.get(client_profile, client_profile)
        checks.append(_Check(
            nombre="Idoneidad del Instrumento — Escala 1-7",
            articulo=Art.A176,
            descripcion_articulo="Evaluación de idoneidad y conveniencia del servicio de inversión",
            resultado="CUMPLE",
            detalle=(
                f"Nivel de riesgo del instrumento ({instrument_risk}/7) compatible con perfil "
                f"'{profile_label}' (máximo: {client_max_risk}/7). "
                f"Margen disponible: {client_max_risk - instrument_risk} nivel(es). "
                "Idoneidad confirmada."
            ),
            datos={
                "riesgo_instrumento":   instrument_risk,
                "riesgo_maximo_perfil": client_max_risk,
                "margen_disponible":    client_max_risk - instrument_risk,
            },
        ))
        confidence_factors.append(0.97)

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 2 — CONCENTRACIÓN DE PORTAFOLIO (≤ 20%)
    # Art. 226 CUCB — Reglas generales de conducta / Obligación de diversificación
    # ══════════════════════════════════════════════════════════════════════════
    if portfolio_value > 0:
        conc = amount / portfolio_value
        if conc > MAX_CONCENTRATION:
            max_allowed = portfolio_value * MAX_CONCENTRATION
            checks.append(_Check(
                nombre="Concentración de Portafolio — Límite 20% (Art. 226)",
                articulo=Art.A226,
                descripcion_articulo=(
                    "Reglas generales de conducta — obligación de diversificación "
                    "y gestión prudente de la cartera del cliente"
                ),
                resultado="NO_CUMPLE",
                detalle=(
                    f"La operación de ${amount:,.2f} MXN representa el {conc*100:.2f}% de la "
                    f"cartera total estimada (${portfolio_value:,.2f} MXN). "
                    f"Excede el límite del {MAX_CONCENTRATION*100:.0f}% por instrumento/emisor. "
                    f"Monto máximo permitido: ${max_allowed:,.2f} MXN. "
                    f"Exceso: ${amount - max_allowed:,.2f} MXN."
                ),
                datos={
                    "monto_operacion":        amount,
                    "cartera_total":          portfolio_value,
                    "concentracion_pct":      round(conc * 100, 2),
                    "limite_pct":             MAX_CONCENTRATION * 100,
                    "exceso_pct":             round((conc - MAX_CONCENTRATION) * 100, 2),
                    "monto_maximo_permitido": round(max_allowed, 2),
                    "exceso_monto":           round(amount - max_allowed, 2),
                },
            ))
            infractions.append(_Infraction(
                codigo="INF-226-001",
                articulo=Art.A226,
                descripcion=(
                    f"Infracción al {Art.A226}: concentración del {conc*100:.2f}% en un solo "
                    f"instrumento/emisor excede el límite del {MAX_CONCENTRATION*100:.0f}% de la "
                    "cartera total del cliente. Vulneración de la obligación de diversificación."
                ),
                severidad="moderada",
                consecuencia=(
                    "La intermediaria deberá justificar documentalmente la concentración. "
                    "Ante pérdidas del cliente, existe riesgo de responsabilidad civil por "
                    "gestión negligente del portafolio."
                ),
                correccion=(
                    f"Reducir el monto de la operación a un máximo de ${max_allowed:,.2f} MXN "
                    f"({MAX_CONCENTRATION*100:.0f}% × ${portfolio_value:,.2f} MXN), o distribuir "
                    f"${amount - max_allowed:,.2f} MXN restantes en otros instrumentos del catálogo "
                    "para mantener una diversificación adecuada."
                ),
            ))
            confidence_factors.append(0.35)
        else:
            checks.append(_Check(
                nombre="Concentración de Portafolio — Límite 20% (Art. 226)",
                articulo=Art.A226,
                descripcion_articulo=(
                    "Reglas generales de conducta — obligación de diversificación "
                    "y gestión prudente de la cartera del cliente"
                ),
                resultado="CUMPLE",
                detalle=(
                    f"Concentración de {conc*100:.2f}% dentro del límite del "
                    f"{MAX_CONCENTRATION*100:.0f}%. "
                    f"Margen disponible antes de alcanzar el límite: "
                    f"{(MAX_CONCENTRATION - conc)*100:.2f}% "
                    f"(${(portfolio_value * MAX_CONCENTRATION - amount):,.2f} MXN adicionales)."
                ),
                datos={
                    "concentracion_pct":  round(conc * 100, 2),
                    "limite_pct":         MAX_CONCENTRATION * 100,
                    "margen_pct":         round((MAX_CONCENTRATION - conc) * 100, 2),
                    "capacidad_adicional": round(portfolio_value * MAX_CONCENTRATION - amount, 2),
                },
            ))
            confidence_factors.append(0.95)
    else:
        checks.append(_Check(
            nombre="Concentración de Portafolio — Límite 20% (Art. 226)",
            articulo=Art.A226,
            descripcion_articulo="Reglas generales de conducta — obligación de diversificación",
            resultado="ADVERTENCIA",
            detalle=(
                "No se dispone del valor de cartera total del cliente para calcular la "
                "concentración. Se recomienda obtener este dato antes de ejecutar la operación."
            ),
            datos={"cartera_disponible": False},
        ))
        confidence_factors.append(0.60)

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 3a — REVELACIÓN DE RIESGOS DEL INSTRUMENTO
    # Art. 87 CUCB — Información al cliente inversionista
    # ══════════════════════════════════════════════════════════════════════════
    if instrument_risk is not None and instrument_risk in LEVEL_REQUIRES_RISK_DISCLOSURE:
        if not risk_disclosure:
            checks.append(_Check(
                nombre="Documentación — Aceptación de Riesgos (Art. 87)",
                articulo=Art.A87,
                descripcion_articulo=(
                    "Obligación de informar al cliente sobre características, riesgos, "
                    "costos y posibles conflictos de interés del instrumento"
                ),
                resultado="NO_CUMPLE",
                detalle=(
                    f"El instrumento '{instrument}' (nivel {instrument_risk}/7) requiere "
                    "documento firmado de 'Aceptación y Conocimiento de Riesgos del Instrumento' "
                    "en el expediente del cliente, el cual no se encuentra registrado."
                ),
                datos={
                    "risk_disclosure_signed": False,
                    "nivel_riesgo": instrument_risk,
                    "documento_requerido": "Aceptación y Conocimiento de Riesgos",
                },
            ))
            infractions.append(_Infraction(
                codigo="INF-087-001",
                articulo=Art.A87,
                descripcion=(
                    f"Infracción al {Art.A87}: falta del documento de revelación de riesgos "
                    f"para el instrumento '{instrument}'. La obligación incluye: naturaleza y "
                    "características del instrumento, riesgos de mercado, crédito, liquidez y "
                    "operativo, así como posibles conflictos de interés de la intermediaria."
                ),
                severidad="grave",
                consecuencia=(
                    "Operación suspendida. Si se ejecutó sin cumplir este requisito, "
                    "el cliente puede reclamar la nulidad de la operación y el reembolso "
                    "total de su inversión más daños y perjuicios."
                ),
                correccion=(
                    "Entregar al cliente el documento de revelación de riesgos del instrumento "
                    "(conforme al Anexo 5 de la CUCB), obtener firma autógrafa o electrónica "
                    "avanzada, y conservar copia en el expediente del cliente."
                ),
            ))
            confidence_factors.append(0.15)
        else:
            checks.append(_Check(
                nombre="Documentación — Aceptación de Riesgos (Art. 87)",
                articulo=Art.A87,
                descripcion_articulo=(
                    "Obligación de informar al cliente sobre características, riesgos, "
                    "costos y posibles conflictos de interés del instrumento"
                ),
                resultado="CUMPLE",
                detalle=(
                    "Documento de 'Aceptación y Conocimiento de Riesgos' firmado y "
                    "registrado en el expediente del cliente."
                ),
                datos={"risk_disclosure_signed": True},
            ))
            confidence_factors.append(0.97)

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 3b — REVELACIÓN DE COSTOS, CARGOS Y GASTOS
    # Art. 195 CUCB — Transparencia en costos de la operación
    # ══════════════════════════════════════════════════════════════════════════
    if instrument_risk is not None and instrument_risk in LEVEL_REQUIRES_COST_DISCLOSURE:
        if not cost_disclosure:
            checks.append(_Check(
                nombre="Documentación — Revelación de Costos (Art. 195)",
                articulo=Art.A195,
                descripcion_articulo=(
                    "Obligación de revelar todos los costos, cargos, comisiones y gastos "
                    "asociados a la operación previo a su ejecución"
                ),
                resultado="NO_CUMPLE",
                detalle=(
                    f"El instrumento '{instrument}' (nivel {instrument_risk}/7) requiere que "
                    "el cliente reciba y firme el documento de revelación de costos antes "
                    "de la ejecución de la operación. Documento ausente en expediente."
                ),
                datos={
                    "cost_disclosure_signed": False,
                    "nivel_riesgo": instrument_risk,
                    "costos_a_revelar": [
                        "Comisión de intermediación (%)",
                        "Spread bid-ask estimado",
                        "Costos de custodia y administración",
                        "Impuestos aplicables (ISR / IVA)",
                        "Cargos por servicio de asesoría",
                    ],
                },
            ))
            infractions.append(_Infraction(
                codigo="INF-195-001",
                articulo=Art.A195,
                descripcion=(
                    f"Infracción potencial al {Art.A195} por falta de revelación de costos. "
                    f"Para instrumentos de nivel ≥ 3/7 ('{instrument}': nivel {instrument_risk}/7), "
                    "es obligatorio informar al cliente TODOS los costos directos e indirectos "
                    "antes de la ejecución de cualquier operación."
                ),
                severidad="grave",
                consecuencia=(
                    "El cliente tiene derecho a reclamar la devolución íntegra de todas las "
                    "comisiones y cargos cobrados sin revelación previa. "
                    "Multa CNBV de 5,000 a 20,000 UDIS por operación (LMV Art. 392 fracc. IV)."
                ),
                correccion=(
                    "Elaborar y entregar documento de revelación de costos que incluya de manera "
                    "detallada: (i) comisión de intermediación expresada en porcentaje y en pesos, "
                    "(ii) estimación del spread bid-ask en el momento de la operación, "
                    "(iii) gastos de custodia anuales, (iv) impuestos aplicables. "
                    "Obtener acuse de recibo firmado por el cliente."
                ),
            ))
            confidence_factors.append(0.20)
        else:
            checks.append(_Check(
                nombre="Documentación — Revelación de Costos (Art. 195)",
                articulo=Art.A195,
                descripcion_articulo=(
                    "Obligación de revelar todos los costos, cargos, comisiones y gastos "
                    "asociados a la operación previo a su ejecución"
                ),
                resultado="CUMPLE",
                detalle=(
                    "Documento de revelación de costos, comisiones y gastos firmado por "
                    "el cliente y registrado en el expediente."
                ),
                datos={"cost_disclosure_signed": True},
            ))
            confidence_factors.append(0.95)

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 3c — PRUEBA DE CONOCIMIENTO (PRODUCTOS COMPLEJOS)
    # Art. 210 CUCB — Evaluación de conveniencia para instrumentos complejos
    # ══════════════════════════════════════════════════════════════════════════
    if instrument_risk is not None and instrument_risk in LEVEL_REQUIRES_KNOWLEDGE_TEST:
        if not knowledge_test:
            checks.append(_Check(
                nombre="Documentación — Prueba de Conocimiento (Art. 210)",
                articulo=Art.A210,
                descripcion_articulo=(
                    "Evaluación de conveniencia — obligación de verificar el conocimiento "
                    "y experiencia del cliente en instrumentos financieros complejos"
                ),
                resultado="NO_CUMPLE",
                detalle=(
                    f"El instrumento '{instrument}' (nivel {instrument_risk}/7) se clasifica como "
                    "PRODUCTO COMPLEJO bajo la CUCB. Se requiere que el cliente haya aprobado "
                    "la 'Prueba de Conocimiento de Productos Complejos' (Anexo 7 CUCB) y que "
                    "el resultado aprobatorio conste en el expediente. Evidencia no localizada."
                ),
                datos={
                    "knowledge_test_signed": False,
                    "nivel_riesgo":          instrument_risk,
                    "clasificacion":         "PRODUCTO COMPLEJO",
                    "anexo_cucb":            "Anexo 7 — Evaluación de Conveniencia",
                },
            ))
            infractions.append(_Infraction(
                codigo="INF-210-001",
                articulo=Art.A210,
                descripcion=(
                    f"Infracción al {Art.A210}: operación en instrumento complejo "
                    f"('{instrument}', nivel {instrument_risk}/7) sin evidencia de evaluación "
                    "de conveniencia aprobada. La intermediaria está obligada a verificar que "
                    "el cliente posee los conocimientos y experiencia necesarios."
                ),
                severidad="grave",
                consecuencia=(
                    "La CNBV puede ordenar la reversión de todas las operaciones en productos "
                    "complejos ejecutadas sin esta evaluación. La intermediaria es responsable "
                    "de las pérdidas generadas al cliente. Sanción: hasta 200,000 UDIS."
                ),
                correccion=(
                    "Aplicar la evaluación de conveniencia del Anexo 7 de la CUCB, que incluye: "
                    "(i) tipos de instrumentos conocidos, (ii) frecuencia y volumen de operaciones "
                    "previas, (iii) nivel educativo y profesión. Si el resultado es no satisfactorio, "
                    "obtener firma de advertencia expresa antes de proceder."
                ),
            ))
            confidence_factors.append(0.15)
        else:
            checks.append(_Check(
                nombre="Documentación — Prueba de Conocimiento (Art. 210)",
                articulo=Art.A210,
                descripcion_articulo=(
                    "Evaluación de conveniencia — obligación de verificar el conocimiento "
                    "y experiencia del cliente en instrumentos financieros complejos"
                ),
                resultado="CUMPLE",
                detalle=(
                    "Prueba de conocimiento de productos complejos aprobada y registrada "
                    "en el expediente. Conveniencia del instrumento verificada."
                ),
                datos={"knowledge_test_signed": True, "clasificacion": "PRODUCTO COMPLEJO"},
            ))
            confidence_factors.append(0.97)

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 4 — TRAZABILIDAD DE LA ORDEN
    # Art. 196 CUCB — Registro y conservación de órdenes de clientes
    # ══════════════════════════════════════════════════════════════════════════
    missing_fields = []
    if not advisor_id:     missing_fields.append("ID del asesor responsable")
    if not instruction_id: missing_fields.append("Folio único de la orden")

    if missing_fields:
        checks.append(_Check(
            nombre="Trazabilidad — Registro de Orden y Asesor (Art. 196)",
            articulo=Art.A196,
            descripcion_articulo="Registro y conservación de órdenes — obligación de trazabilidad",
            resultado="ADVERTENCIA",
            detalle=(
                f"Campos de trazabilidad incompletos: {', '.join(missing_fields)}. "
                "Estos datos son obligatorios para cumplir con los requisitos de "
                "auditoría y supervisión de la CNBV."
            ),
            datos={"faltantes": missing_fields, "advisor_id": advisor_id, "instruction_id": instruction_id},
        ))
        confidence_factors.append(0.65)
    else:
        checks.append(_Check(
            nombre="Trazabilidad — Registro de Orden y Asesor (Art. 196)",
            articulo=Art.A196,
            descripcion_articulo="Registro y conservación de órdenes — obligación de trazabilidad",
            resultado="CUMPLE",
            detalle=(
                f"Orden '{instruction_id}' registrada con asesor '{advisor_id}'. "
                "Trazabilidad completa para fines de auditoría CNBV."
            ),
            datos={"advisor_id": advisor_id, "instruction_id": instruction_id},
        ))
        confidence_factors.append(0.95)

    # ══════════════════════════════════════════════════════════════════════════
    # CONSOLIDACIÓN Y DICTAMEN FINAL
    # ══════════════════════════════════════════════════════════════════════════
    violations = [c for c in checks if c.resultado == "NO_CUMPLE"]
    warnings   = [c for c in checks if c.resultado == "ADVERTENCIA"]

    if violations:
        status = "NO_CUMPLE"
    elif warnings:
        status = "CUMPLE_CON_OBSERVACIONES"
    else:
        status = "CUMPLE"

    confidence = round(
        sum(confidence_factors) / len(confidence_factors) * 100, 1
    ) if confidence_factors else 85.0

    dictamen_id = f"DCT-{str(uuid.uuid4())[:6].upper()}"

    return {
        "dictamen_id":      dictamen_id,
        "timestamp":        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "version_normativa":"CUCB-2024",
        "status":           status,
        "confidence":       confidence,
        "total_checks":     len(checks),
        "violations_count": len(violations),
        "warnings_count":   len(warnings),
        "checks":           [_check_to_dict(c) for c in checks],
        "infractions":      [_infraction_to_dict(i) for i in infractions],
        "texto_dictamen":   _build_dictamen_text(
            dictamen_id, status, infractions, perfil_cliente, instrument
        ),
        "marco_normativo": [
            "Circular Única de Casas de Bolsa (CUCB) — CNBV, vigente 2024",
            "Ley del Mercado de Valores — Arts. 171-178, 392-393",
            "Disposiciones de carácter general CNBV para Servicios de Inversión",
            "Normas AMIB de Mejores Prácticas — Sección III, Capítulos 4-7",
            "Normas Internacionales IOSCO — Principios de Conducta del Intermediario",
        ],
    }


# ─────────────────────────────────────────────────────────────────────────────
#  HELPERS INTERNOS
# ─────────────────────────────────────────────────────────────────────────────

def _suggest_instrument(max_risk: int) -> str:
    """Sugiere un instrumento alternativo dado el nivel máximo de riesgo permitido."""
    suggestions = {1: "CETES", 2: "BONOS", 3: "FONDOS", 4: "EUROBONOS", 5: "FIBRA", 6: "ACCIONES"}
    return suggestions.get(max_risk, "CETES")


def _check_to_dict(c: _Check) -> dict:
    return {
        "nombre":               c.nombre,
        "articulo":             c.articulo,
        "descripcion_articulo": c.descripcion_articulo,
        "resultado":            c.resultado,
        "detalle":              c.detalle,
        "datos":                c.datos,
    }


def _infraction_to_dict(i: _Infraction) -> dict:
    return {
        "codigo":       i.codigo,
        "articulo":     i.articulo,
        "descripcion":  i.descripcion,
        "severidad":    i.severidad,
        "consecuencia": i.consecuencia,
        "correccion":   i.correccion,
    }


def _build_dictamen_text(
    dictamen_id: str,
    status: str,
    infractions: List[_Infraction],
    perfil_cliente: Any,
    instrument: str,
) -> str:
    client_name = getattr(perfil_cliente, "name", "Cliente")
    client_id   = getattr(perfil_cliente, "client_id", "N/A")
    ts          = datetime.now().strftime("%d/%m/%Y %H:%M")

    encabezado = (
        f"DICTAMEN DE AUDITORÍA DE CUMPLIMIENTO NORMATIVO\n"
        f"Circular Única de Casas de Bolsa — CNBV 2024\n"
        f"Folio: {dictamen_id}  |  Fecha: {ts}\n"
        f"Cliente: {client_name} ({client_id})  |  Instrumento: {instrument}\n"
    )

    if status == "CUMPLE":
        cuerpo = (
            "Con base en el análisis automatizado realizado por el Agente de Contraloría IA "
            "(CUCB-2024), se determina que la instrucción de inversión presentada ES CONFORME "
            "con la Circular Única de Casas de Bolsa vigente, emitida por la CNBV. "
            "La operación acredita idoneidad del instrumento (Art. 176), concentración dentro "
            "de parámetros (Art. 226) y documentación completa (Arts. 87, 195). "
            "Se AUTORIZA su ejecución sujeta a revisión final del Oficial de Cumplimiento designado "
            "y al registro en el sistema de bitácoras de la intermediaria."
        )
    elif status == "CUMPLE_CON_OBSERVACIONES":
        cuerpo = (
            "La instrucción presenta conformidad sustancial con la CUCB; no obstante, se "
            "detectan observaciones menores que requieren atención antes de la ejecución "
            "definitiva. No se identifican infracciones graves. Se recomienda subsanar las "
            "advertencias documentadas para evitar observaciones en revisiones de la CNBV "
            "y garantizar la integridad del expediente del cliente."
        )
    else:
        articulos_citados = " | ".join(sorted(set(i.articulo for i in infractions)))
        cuerpo = (
            f"Con base en el análisis automatizado (CUCB-2024), este Agente de Contraloría "
            f"determina que la instrucción de inversión PRESENTA {len(infractions)} "
            f"INCUMPLIMIENTO(S) A LA CIRCULAR ÚNICA DE CASAS DE BOLSA. "
            f"Referencias normativas: {articulos_citados}. "
            "LA OPERACIÓN NO DEBE EJECUTARSE en su estado actual. "
            "Se requiere la corrección inmediata de todas las irregularidades documentadas y "
            "nueva revisión por el Oficial de Cumplimiento previo a cualquier ejecución. "
            "La intermediaria podría ser sujeta a procedimientos administrativos sancionatorios "
            "por parte de la CNBV, con multas de hasta 200,000 UDIS por operación, conforme "
            "a lo establecido en los Arts. 392-393 de la Ley del Mercado de Valores."
        )

    return encabezado + "\n" + cuerpo

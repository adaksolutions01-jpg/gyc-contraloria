"""
SalesValidatorAgent — Agente de Validación de Prácticas de Venta
Circular Única de Casas de Bolsa (CUCB) | CNBV 2024

Orquesta la validación de instrucciones de clientes delegando el núcleo de
cumplimiento a `check_compliance_cucb`, que aplica la escala de riesgo 1-7,
el límite de concentración del 20% y los requisitos documentales (Arts. 87,
176, 195, 210, 226 CUCB).
"""

import uuid
from datetime import datetime
from typing import Any, Dict, List

from app.models.investment import ClientProfile
from app.services.cucb_compliance import check_compliance_cucb

VERSION = "2.0"


class SalesValidatorAgent:
    """
    Agente de contraloría para prácticas de venta.

    Flujo por instrucción:
      1. Verificar existencia y estado del cliente en el registro.
      2. Delegar verificaciones CUCB a check_compliance_cucb().
      3. Mapear el dictamen al formato de respuesta del agente.
      4. Agregar alertas según severidad de infracciones.
    """

    def validate_batch(
        self,
        instructions: List[dict],
        client_profiles: Dict[str, ClientProfile],
    ) -> Dict[str, Any]:
        results = [
            self._validate_single(instr, client_profiles) for instr in instructions
        ]

        compliant = sum(1 for r in results if r["status"] == "CUMPLE")
        total = len(results)

        return {
            "batch_id":          f"BCH-{str(uuid.uuid4())[:6].upper()}",
            "timestamp":         datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "agent":             f"SalesValidatorAgent v{VERSION}",
            "total_instructions": total,
            "compliant":         compliant,
            "non_compliant":     total - compliant,
            "total_alerts":      sum(len(r["alerts"]) for r in results),
            "compliance_rate":   round(compliant / total * 100, 1) if total else 0.0,
            "results":           results,
        }

    def _validate_single(
        self,
        instr: dict,
        client_profiles: Dict[str, ClientProfile],
    ) -> Dict[str, Any]:
        client_id = instr.get("client_id", "")
        profile   = client_profiles.get(client_id)

        # ── Verificación previa: existencia del cliente ───────────────────────
        if profile is None:
            dictamen = {
                "dictamen_id":      f"DCT-{str(uuid.uuid4())[:6].upper()}",
                "timestamp":        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "version_normativa":"CUCB-2024",
                "status":           "NO_CUMPLE",
                "confidence":       10.0,
                "total_checks":     1,
                "violations_count": 1,
                "warnings_count":   0,
                "checks": [{
                    "nombre":               "Existencia y Registro del Cliente",
                    "articulo":             "Art. 130 CUCB",
                    "descripcion_articulo": "Obligación de contratos de intermediación vigentes",
                    "resultado":            "NO_CUMPLE",
                    "detalle": (
                        f"Cliente '{client_id}' no localizado en el sistema de registro. "
                        "Sin contrato de intermediación vigente, no es posible procesar "
                        "ninguna instrucción. Art. 130 CUCB — Contratos de Intermediación."
                    ),
                    "datos": {"client_id": client_id},
                }],
                "infractions": [{
                    "codigo":      "INF-130-001",
                    "articulo":    "Art. 130 CUCB",
                    "descripcion": (
                        f"Infracción al Art. 130 CUCB: instrucción recibida de cliente "
                        f"'{client_id}' sin contrato de intermediación registrado en el sistema."
                    ),
                    "severidad":    "grave",
                    "consecuencia": "Operación bloqueada. Riesgo de sanción administrativa CNBV.",
                    "correccion":   "Formalizar contrato de intermediación y registrar al cliente.",
                }],
                "texto_dictamen": (
                    f"DICTAMEN — Folio: {str(uuid.uuid4())[:6].upper()}\n"
                    f"OPERACIÓN BLOQUEADA: Cliente '{client_id}' no registrado. "
                    "Infracción al Art. 130 CUCB."
                ),
                "marco_normativo": ["Art. 130 CUCB — Contratos de Intermediación"],
            }
            return self._build_result(instr, None, dictamen, extra_alerts=[
                {"type": "Incumplimiento CUCB", "severity": "critica"}
            ])

        # ── Delegación a check_compliance_cucb ───────────────────────────────
        dictamen = check_compliance_cucb(instr, profile)
        return self._build_result(instr, profile, dictamen)

    def _build_result(
        self,
        instr: dict,
        profile: Any,
        dictamen: dict,
        extra_alerts: list | None = None,
    ) -> Dict[str, Any]:
        """Mapea el dictamen CUCB al formato de respuesta del agente."""
        alerts = list(extra_alerts or [])

        for infraction in dictamen.get("infractions", []):
            sev = _severity_from_infraction(infraction["severidad"])
            type_label = _type_from_infraction_code(infraction["codigo"])
            alerts.append({"type": type_label, "severity": sev})

        cucb_status = dictamen["status"]
        if cucb_status == "CUMPLE":
            agent_status = "CUMPLE"
        else:
            agent_status = "NO_CUMPLE"

        return {
            "instruction_id": instr.get("instruction_id", str(uuid.uuid4())[:8]),
            "client_id":      instr.get("client_id", ""),
            "client_name":    profile.name if profile else "Desconocido",
            "instrument":     str(instr.get("instrument", "")).upper(),
            "amount":         float(instr.get("amount", 0)),
            "operation":      instr.get("operation", "N/A"),
            "status":         agent_status,
            "confidence":     dictamen["confidence"],
            "violations":     [
                c["detalle"] for c in dictamen["checks"] if c["resultado"] == "NO_CUMPLE"
            ],
            "observations": [
                c["detalle"] for c in dictamen["checks"] if c["resultado"] == "CUMPLE"
            ],
            "alerts":   alerts,
            "dictamen": dictamen,  # dictamen CUCB completo con infracciones y artículos
        }


# ─────────────────────────────────────────────────────────────────────────────
#  HELPERS DE MAPEO
# ─────────────────────────────────────────────────────────────────────────────

def _severity_from_infraction(severidad: str) -> str:
    return {"grave": "alta", "moderada": "media", "leve": "baja"}.get(severidad, "media")


def _type_from_infraction_code(codigo: str) -> str:
    mapping = {
        "INF-176": "Perfil Inadecuado",
        "INF-226": "Concentración Excesiva",
        "INF-087": "Sin Revelación de Riesgos",
        "INF-195": "Sin Revelación de Costos",
        "INF-210": "Producto Complejo Sin Evaluación",
        "INF-130": "Incumplimiento CUCB",
        "INF-196": "Falta de Trazabilidad",
    }
    prefix = codigo[:7]
    return mapping.get(prefix, "Incumplimiento CUCB")

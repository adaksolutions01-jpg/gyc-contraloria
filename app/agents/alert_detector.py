import random
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List


class AlertDetectorAgent:
    """
    Agente de detección temprana de malas prácticas y alertas de cumplimiento.
    Genera un conjunto representativo de alertas para demostración operativa.
    """

    VERSION = "1.0"

    _CATALOG: List[Dict[str, Any]] = [
        {
            "type": "Precio Fuera de Mercado",
            "severity": "critica",
            "client_id": "CLI-0067",
            "advisor": "ADV-203",
            "description": (
                "Precio de operación en ACCIONES detectado 8.3% sobre precio de mercado. "
                "Posible error de captura o práctica desleal de precio."
            ),
            "legal_ref": "Art. 228 CUCB — Ejecución en Mejores Condiciones de Mercado",
        },
        {
            "type": "Incumplimiento CUCB",
            "severity": "critica",
            "client_id": "CLI-0012",
            "advisor": "ADV-203",
            "description": (
                "Operación ejecutada sin contrato de intermediación vigente en el sistema. "
                "Registro CID ausente en el módulo de contratos."
            ),
            "legal_ref": "Art. 45 CUCB — Contratos de Intermediación Bursátil",
        },
        {
            "type": "Sin Revelación de Riesgos",
            "severity": "alta",
            "client_id": "CLI-0023",
            "advisor": "ADV-112",
            "description": (
                "Operación de DERIVADOS (Futuros IPC) ejecutada sin evidencia de "
                "revelación de riesgos firmada en el expediente del cliente."
            ),
            "legal_ref": "Art. 87 CUCB — Revelación de Información al Cliente Inversionista",
        },
        {
            "type": "Perfil Inadecuado",
            "severity": "alta",
            "client_id": "CLI-0091",
            "advisor": "ADV-087",
            "description": (
                "Cliente con perfil CONSERVADOR instruye compra de opciones de renta variable "
                "(DERIVADOS). Desviación de perfil de riesgo declarado detectada por el sistema."
            ),
            "legal_ref": "Art. 226 CUCB — Idoneidad del Servicio de Inversión",
        },
        {
            "type": "Conflicto de Interés",
            "severity": "alta",
            "client_id": "CLI-0178",
            "advisor": "ADV-055",
            "description": (
                "Asesor recomienda instrumento emitido por empresa relacionada al grupo financiero "
                "sin revelación expresa del conflicto de interés al cliente."
            ),
            "legal_ref": "Art. 160 CUCB — Gestión de Conflictos de Interés",
        },
        {
            "type": "Concentración Excesiva",
            "severity": "media",
            "client_id": "CLI-0145",
            "advisor": "ADV-112",
            "description": (
                "Instrucción implica concentración del 45% del portafolio del cliente "
                "en un solo emisor. Excede límite del 30% establecido en lineamientos CNBV."
            ),
            "legal_ref": "Lineamientos de Diversificación de Portafolio CNBV 2023",
        },
        {
            "type": "Operación Repetitiva (Churning)",
            "severity": "media",
            "client_id": "CLI-0034",
            "advisor": "ADV-087",
            "description": (
                "Cliente registra 12 operaciones de compra-venta en el mismo instrumento "
                "en un periodo de 3 días hábiles. Patrón consistente con posible churning."
            ),
            "legal_ref": "Art. 299 CUCB — Prácticas Desleales de Intermediación",
        },
        {
            "type": "Volumen Inusual",
            "severity": "media",
            "client_id": "CLI-0203",
            "advisor": "ADV-112",
            "description": (
                "Volumen de operación en FIBRA excede 5.2x el promedio histórico mensual "
                "del cliente. Requiere validación PLD/FT por el área de cumplimiento."
            ),
            "legal_ref": "Disposiciones PLD/FT CNBV 2022 — Operaciones Inusuales",
        },
    ]

    _SEVERITY_ORDER = {"critica": 0, "alta": 1, "media": 2, "baja": 3}

    def get_alerts(self) -> List[Dict[str, Any]]:
        base_time = datetime.now()
        alerts = []

        for item in self._CATALOG:
            delta = timedelta(hours=random.randint(0, 72))
            alerts.append(
                {
                    "alert_id": f"ALT-{str(uuid.uuid4())[:6].upper()}",
                    "timestamp": (base_time - delta).strftime("%Y-%m-%d %H:%M"),
                    "type": item["type"],
                    "severity": item["severity"],
                    "client_id": item["client_id"],
                    "advisor_id": item["advisor"],
                    "description": item["description"],
                    "legal_reference": item["legal_ref"],
                    "resolved": random.choice([True, False, False]),  # ~33 % resueltas
                    "agent": f"AlertDetectorAgent v{self.VERSION}",
                }
            )

        return sorted(alerts, key=lambda a: self._SEVERITY_ORDER.get(a["severity"], 9))

    def get_stats(self) -> Dict[str, Any]:
        alerts = self.get_alerts()
        severity_counts: Dict[str, int] = {"critica": 0, "alta": 0, "media": 0, "baja": 0}
        for alert in alerts:
            severity_counts[alert["severity"]] = severity_counts.get(alert["severity"], 0) + 1

        resolved = sum(1 for a in alerts if a["resolved"])
        total = len(alerts)

        return {
            "total": total,
            "unresolved": total - resolved,
            "resolved": resolved,
            "resolution_rate": round(resolved / total * 100, 1) if total else 0,
            "by_severity": severity_counts,
        }

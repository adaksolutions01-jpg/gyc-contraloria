from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class AlertSeverity(str, Enum):
    BAJA = "baja"
    MEDIA = "media"
    ALTA = "alta"
    CRITICA = "critica"


class AlertType(str, Enum):
    PERFIL_INADECUADO = "Perfil Inadecuado"
    SIN_REVELACION = "Sin Revelación de Riesgos"
    CONCENTRACION_EXCESIVA = "Concentración Excesiva"
    CONFLICTO_INTERES = "Conflicto de Interés"
    PRECIO_FUERA_MERCADO = "Precio Fuera de Mercado"
    VOLUMEN_INUSUAL = "Volumen Inusual"
    OPERACION_REPETITIVA = "Operación Repetitiva (Churning)"
    INCUMPLIMIENTO_CUCB = "Incumplimiento CUCB"


@dataclass
class ComplianceAlert:
    """Alerta de cumplimiento generada por agentes de contraloría."""
    alert_id: str
    alert_type: AlertType
    severity: AlertSeverity
    client_id: str
    instruction_id: str
    description: str
    legal_reference: str
    agent: str = "AlertDetectorAgent"
    resolved: bool = False
    timestamp: datetime = field(default_factory=datetime.now)

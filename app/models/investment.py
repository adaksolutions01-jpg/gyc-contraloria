from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List


class RiskProfile(str, Enum):
    CONSERVADOR = "conservador"
    MODERADO = "moderado"
    AGRESIVO = "agresivo"
    MUY_AGRESIVO = "muy_agresivo"


class InstrumentType(str, Enum):
    CETES = "CETES"
    BONOS = "BONOS"
    ACCIONES = "ACCIONES"
    FIBRA = "FIBRA"
    DERIVADOS = "DERIVADOS"
    FONDOS = "FONDOS"
    EUROBONOS = "EUROBONOS"


class InstructionStatus(str, Enum):
    PENDIENTE = "pendiente"
    VALIDADA = "validada"
    RECHAZADA = "rechazada"
    ALERTA = "alerta"


@dataclass
class ClientProfile:
    """Perfil de cliente para validación de idoneidad (Art. 176 / 226 CUCB)."""
    client_id: str
    name: str
    risk_profile: RiskProfile
    investment_horizon_months: int
    net_worth: float          # MXN — patrimonio neto declarado (Cuestionario CUCB)
    annual_income: float      # MXN — ingreso anual declarado
    experience_years: int
    authorized_instruments: List[str] = field(default_factory=list)
    portfolio_value: float = 0.0  # MXN — valor actual de la cartera administrada (Art. 226)


@dataclass
class InvestmentInstruction:
    """Instrucción de inversión individual recibida de un cliente."""
    instruction_id: str
    client_id: str
    instrument: str           # InstrumentType value
    operation: str            # COMPRA | VENTA
    amount: float             # MXN
    price: float
    risk_disclosure_signed: bool = False
    advisor_id: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    status: InstructionStatus = InstructionStatus.PENDIENTE
    notes: str = ""


@dataclass
class InvestmentStrategy:
    """Estrategia de inversión sujeta a auditoría de contraloría."""
    strategy_id: str
    name: str
    instrument: str           # InstrumentType value
    operation: str            # COMPRA | VENTA
    entry_price: float
    stop_loss: float
    take_profit: float
    allocation_pct: float     # % del portafolio
    risk_profile_target: str  # RiskProfile value
    horizon_days: int
    rationale: str = ""

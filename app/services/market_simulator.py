import math
import random
from typing import Dict, List


class MarketSimulator:
    """
    Simulador de precios de mercado basado en Movimiento Browniano Geométrico.
    No usa APIs externas; genera fluctuaciones deterministas con ruido controlado.
    """

    BASE_PRICES: Dict[str, float] = {
        "CETES": 10.0000,
        "BONOS": 98.5000,
        "ACCIONES": 185.40,
        "FIBRA": 15.750,
        "DERIVADOS": 1250.00,
        "FONDOS": 22.350,
        "EUROBONOS": 95.200,
    }

    VOLATILITY: Dict[str, float] = {
        "CETES": 0.0008,
        "BONOS": 0.0045,
        "ACCIONES": 0.0240,
        "FIBRA": 0.0175,
        "DERIVADOS": 0.0450,
        "FONDOS": 0.0110,
        "EUROBONOS": 0.0150,
    }

    DRIFT = 0.00008  # leve sesgo alcista anualizado / 252

    def get_price(self, instrument: str) -> float:
        base = self.BASE_PRICES.get(str(instrument), 100.0)
        vol = self.VOLATILITY.get(str(instrument), 0.02)
        dt = 1 / 252
        shock = random.gauss(0, 1)
        price = base * math.exp((self.DRIFT - 0.5 * vol**2) * dt + vol * math.sqrt(dt) * shock)
        return round(price, 4)

    def get_price_history(self, instrument: str, days: int = 30) -> List[Dict]:
        base = self.BASE_PRICES.get(str(instrument), 100.0)
        vol = self.VOLATILITY.get(str(instrument), 0.02)
        dt = 1 / 252
        current = base
        prices = []

        for day in range(days, 0, -1):
            shock = random.gauss(0, 1)
            current = current * math.exp(
                (self.DRIFT - 0.5 * vol**2) * dt + vol * math.sqrt(dt) * shock
            )
            prices.append({"day": days - day + 1, "price": round(current, 4)})

        return prices

    def get_all_prices(self) -> Dict[str, float]:
        return {instr: self.get_price(instr) for instr in self.BASE_PRICES}

    def get_base_price(self, instrument: str) -> float:
        return self.BASE_PRICES.get(str(instrument), 100.0)

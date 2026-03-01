"""
Agente Fundamentalista: analisa rácios financeiros e gera um score de valuation.
"""
import logging
from typing import Dict
from tools.fundamental import FundamentalData
from config.settings import (
    FUNDAMENTAL_BUY_THRESHOLD,
    FUNDAMENTAL_SELL_THRESHOLD,
    FUNDAMENTAL_HOLD_CONFIDENCE
)

logger = logging.getLogger(__name__)

class FundamentalAgent:
    def __init__(self):
        self.fd = FundamentalData()

    def analyze(self, symbol: str) -> Dict:
        """
        Retorna análise fundamentalista para o símbolo.
        Inclui score (0..1), label e justificação.
        """
        result = self.fd.score_company(symbol)
        if not result.get("ratios"):
            logger.warning(f"Dados fundamentalistas insuficientes para {symbol}")
            return {
                "symbol": symbol,
                "signal": "HOLD",
                "confidence": 0.0,
                "reason": "Dados fundamentalistas insuficientes.",
                "fundamental_score": 0.5,
                "valuation_label": "NEUTRAL",
                "ratios": {}
            }

        # Converter score em sinal BUY/SELL/HOLD usando thresholds configuráveis
        score = result["fundamental_score"]
        if score > FUNDAMENTAL_BUY_THRESHOLD:
            signal = "BUY"
            confidence = score
        elif score < FUNDAMENTAL_SELL_THRESHOLD:
            signal = "SELL"
            confidence = 1 - score  # inverso para confiança na venda
        else:
            signal = "HOLD"
            confidence = FUNDAMENTAL_HOLD_CONFIDENCE

        return {
            "symbol": symbol,
            "signal": signal,
            "confidence": round(confidence, 2),
            "reason": result["reason"],
            "fundamental_score": score,
            "valuation_label": result["valuation_label"],
            "ratios": result["ratios"]
        }

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    fa = FundamentalAgent()
    print(fa.analyze("AAPL"))

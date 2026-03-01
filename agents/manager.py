import logging
from typing import Dict, Optional
from agents.technical_agent import generate_signal as technical_signal
from agents.sentiment_agent import SentimentAgent
from agents.fundamental_agent import FundamentalAgent
from tools.database import insert_decision
from datetime import datetime
import pandas as pd
from config.settings import (
    TECH_WEIGHT, SENT_WEIGHT, FUND_WEIGHT,
    MANAGER_BUY_THRESHOLD, MANAGER_SELL_THRESHOLD,
    SENTIMENT_DEFAULT_CONFIDENCE, FUNDAMENTAL_DEFAULT_CONFIDENCE
)

logger = logging.getLogger(__name__)

class ManagerAgent:
    def __init__(self,
                 tech_weight: Optional[float] = None,
                 sent_weight: Optional[float] = None,
                 fund_weight: Optional[float] = None):
        """
        Gestor que combina sinais técnico, sentimento e fundamental.
        Se os pesos não forem fornecidos, usa os valores do settings.
        """
        # Usar valores do settings se não especificados
        self.tech_weight = tech_weight if tech_weight is not None else TECH_WEIGHT
        self.sent_weight = sent_weight if sent_weight is not None else SENT_WEIGHT
        self.fund_weight = fund_weight if fund_weight is not None else FUND_WEIGHT

        # Normalizar para soma = 1 (opcional, mas evita biases)
        total = self.tech_weight + self.sent_weight + self.fund_weight
        if total > 0:
            self.tech_weight /= total
            self.sent_weight /= total
            self.fund_weight /= total

        self.sentiment_agent = SentimentAgent()
        self.fundamental_agent = FundamentalAgent()

    def _signal_to_value(self, signal: str) -> float:
        mapping = {"BUY": 1.0, "SELL": -1.0, "HOLD": 0.0}
        return mapping.get(signal, 0.0)

    def _value_to_signal(self, value: float) -> str:
        if value > MANAGER_BUY_THRESHOLD:
            return "BUY"
        elif value < MANAGER_SELL_THRESHOLD:
            return "SELL"
        else:
            return "HOLD"

    def combine_signals(self,
                        tech_signal: Dict,
                        sent_signal: Dict,
                        fund_signal: Dict,
                        price: Optional[float] = None) -> Dict:
        tech_val = self._signal_to_value(tech_signal.get("signal", "HOLD"))
        sent_val = sent_signal.get("sentiment_score", 0.0)
        fund_val = (fund_signal.get("fundamental_score", 0.5) - 0.5) * 2  # mapeia 0..1 para -1..1

        combined_val = (self.tech_weight * tech_val +
                        self.sent_weight * sent_val +
                        self.fund_weight * fund_val)

        tech_conf = tech_signal.get("confidence", 0.0)
        sent_conf = sent_signal.get("confidence", SENTIMENT_DEFAULT_CONFIDENCE)
        fund_conf = fund_signal.get("confidence", FUNDAMENTAL_DEFAULT_CONFIDENCE)
        combined_conf = (tech_conf + sent_conf + fund_conf) / 3
        combined_conf = min(combined_conf, 1.0)

        final_signal = self._value_to_signal(combined_val)

        reason = (
            f"Técnico: {tech_signal['signal']} (conf={tech_conf:.2f}) | "
            f"Sentimento: {sent_signal['sentiment_label']} (score={sent_val:.2f}) | "
            f"Fundamental: {fund_signal['valuation_label']} (score={fund_val:.2f}) | "
            f"Combinação: valor={combined_val:.2f} -> {final_signal}"
        )

        ts = tech_signal.get("timestamp")
        if ts is None or (isinstance(ts, pd._libs.tslibs.nattype.NaTType) or pd.isna(ts)):
            ts = datetime.now()

        decision = {
            "symbol": tech_signal.get("symbol", "DESCONHECIDO"),
            "timestamp": ts,
            "signal": final_signal,
            "confidence": round(combined_conf, 2),
            "reason": reason,
            "price_at_decision": price,
            "details": {
                "technical": tech_signal,
                "sentiment": sent_signal,
                "fundamental": fund_signal,
                "combined_value": round(combined_val, 2),
                "weights": {
                    "tech": self.tech_weight,
                    "sent": self.sent_weight,
                    "fund": self.fund_weight
                }
            }
        }

        try:
            insert_decision(decision)
        except Exception as e:
            logger.error(f"Erro ao guardar decisão: {e}")

        return decision

    def analyze(self, symbol: str, company_name: Optional[str] = None, price: Optional[float] = None) -> Dict:
        tech = technical_signal(symbol)
        sent = self.sentiment_agent.analyze(symbol, company_name or symbol)
        fund = self.fundamental_agent.analyze(symbol)
        return self.combine_signals(tech, sent, fund, price)

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    manager = ManagerAgent()
    resultado = manager.analyze("AAPL", "Apple")
    print(resultado)

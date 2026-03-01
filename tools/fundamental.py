"""
Ferramentas para obtenção de dados fundamentalistas e macroeconómicos.
Fontes: Alpha Vantage, IEX Cloud (futuro), FRED (macro).
"""
import os
import logging
import requests
import pandas as pd
from typing import Dict, Optional, Any
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

class FundamentalData:
    def __init__(self):
        self.alpha_vantage_key = os.getenv("ALPHA_VANTAGE_API_KEY")
        # self.iex_key = os.getenv("IEX_CLOUD_API_KEY")  # para futuro
        # self.fred_key = os.getenv("FRED_API_KEY")      # para macro

    # =========================================================================
    # Alpha Vantage - Dados Fundamentalistas
    # =========================================================================

    def get_income_statement(self, symbol: str) -> Optional[Dict]:
        """Busca demonstração de resultados anual da Alpha Vantage."""
        if not self.alpha_vantage_key:
            logger.warning("Alpha Vantage API key não configurada.")
            return None
        try:
            url = "https://www.alphavantage.co/query"
            params = {
                "function": "INCOME_STATEMENT",
                "symbol": symbol,
                "apikey": self.alpha_vantage_key
            }
            response = requests.get(url, params=params)
            data = response.json()
            if "annualReports" in data:
                return data["annualReports"]
            else:
                logger.error(f"Resposta inesperada: {data}")
                return None
        except Exception as e:
            logger.error(f"Erro ao buscar income statement: {e}")
            return None

    def get_balance_sheet(self, symbol: str) -> Optional[Dict]:
        """Busca balanço anual da Alpha Vantage."""
        if not self.alpha_vantage_key:
            return None
        try:
            url = "https://www.alphavantage.co/query"
            params = {
                "function": "BALANCE_SHEET",
                "symbol": symbol,
                "apikey": self.alpha_vantage_key
            }
            response = requests.get(url, params=params)
            data = response.json()
            if "annualReports" in data:
                return data["annualReports"]
            else:
                logger.error(f"Resposta inesperada: {data}")
                return None
        except Exception as e:
            logger.error(f"Erro ao buscar balance sheet: {e}")
            return None

    def get_cash_flow(self, symbol: str) -> Optional[Dict]:
        """Busca fluxo de caixa anual da Alpha Vantage."""
        if not self.alpha_vantage_key:
            return None
        try:
            url = "https://www.alphavantage.co/query"
            params = {
                "function": "CASH_FLOW",
                "symbol": symbol,
                "apikey": self.alpha_vantage_key
            }
            response = requests.get(url, params=params)
            data = response.json()
            if "annualReports" in data:
                return data["annualReports"]
            else:
                logger.error(f"Resposta inesperada: {data}")
                return None
        except Exception as e:
            logger.error(f"Erro ao buscar cash flow: {e}")
            return None

    def get_company_overview(self, symbol: str) -> Optional[Dict]:
        """Busca visão geral da empresa (inclui rácios como P/E, ROE, etc.)."""
        if not self.alpha_vantage_key:
            return None
        try:
            url = "https://www.alphavantage.co/query"
            params = {
                "function": "OVERVIEW",
                "symbol": symbol,
                "apikey": self.alpha_vantage_key
            }
            response = requests.get(url, params=params)
            data = response.json()
            if "Symbol" in data:
                return data
            else:
                logger.error(f"Resposta inesperada: {data}")
                return None
        except Exception as e:
            logger.error(f"Erro ao buscar overview: {e}")
            return None

    def get_earnings(self, symbol: str) -> Optional[Dict]:
        """Busca dados de earnings (anuais e trimestrais)."""
        if not self.alpha_vantage_key:
            return None
        try:
            url = "https://www.alphavantage.co/query"
            params = {
                "function": "EARNINGS",
                "symbol": symbol,
                "apikey": self.alpha_vantage_key
            }
            response = requests.get(url, params=params)
            data = response.json()
            if "annualEarnings" in data:
                return data
            else:
                logger.error(f"Resposta inesperada: {data}")
                return None
        except Exception as e:
            logger.error(f"Erro ao buscar earnings: {e}")
            return None

    # =========================================================================
    # Rácios e Métricas Derivadas
    # =========================================================================

    def calculate_ratios(self, symbol: str) -> Dict[str, Any]:
        """
        Calcula um conjunto de rácios fundamentalistas.
        Retorna dicionário com os valores mais recentes e scores.
        """
        overview = self.get_company_overview(symbol)
        if not overview:
            return {}

        ratios = {}
        try:
            # Rácios diretamente do overview
            ratios["pe_ratio"] = float(overview.get("PERatio", 0))
            ratios["peg_ratio"] = float(overview.get("PEGRatio", 0))
            ratios["price_to_sales"] = float(overview.get("PriceToSalesRatioTTM", 0))
            ratios["price_to_book"] = float(overview.get("PriceToBookRatio", 0))
            ratios["debt_to_equity"] = float(overview.get("DebtToEquity", 0))
            ratios["return_on_equity"] = float(overview.get("ReturnOnEquityTTM", 0))
            ratios["return_on_assets"] = float(overview.get("ReturnOnAssetsTTM", 0))
            ratios["profit_margin"] = float(overview.get("ProfitMargin", 0))
            ratios["operating_margin"] = float(overview.get("OperatingMarginTTM", 0))
            ratios["dividend_yield"] = float(overview.get("DividendYield", 0))
            ratios["beta"] = float(overview.get("Beta", 0))
            ratios["market_cap"] = float(overview.get("MarketCapitalization", 0))
        except (ValueError, TypeError) as e:
            logger.error(f"Erro ao converter valores do overview: {e}")

        return ratios

    # =========================================================================
    # Dados Macroeconómicos (FRED) - placeholder
    # =========================================================================

    def get_fred_data(self, series_id: str) -> Optional[pd.DataFrame]:
        """
        Placeholder para dados macro da FRED (Federal Reserve).
        Ex: GDP, CPI, taxa de desemprego, etc.
        """
        # Implementação futura
        logger.warning("FRED API ainda não implementada.")
        return None

    # =========================================================================
    # Métricas de Valuation (scores)
    # =========================================================================

    def score_company(self, symbol: str) -> Dict[str, Any]:
        """
        Gera um score fundamentalista (0 a 1) baseado nos rácios.
        Retorna também os rácios individuais e uma justificação.
        """
        ratios = self.calculate_ratios(symbol)
        if not ratios:
            return {
                "symbol": symbol,
                "fundamental_score": 0.5,  # neutro
                "valuation_label": "NEUTRAL",
                "reason": "Dados insuficientes para análise fundamentalista.",
                "ratios": {}
            }

        # Critérios de exemplo (devem ser ajustados consoante setor/mercado)
        score = 0.5  # começa neutro
        reasons = []

        # P/E (baixo é melhor, mas depende do setor)
        if ratios.get("pe_ratio", 0) > 0:
            if ratios["pe_ratio"] < 15:
                score += 0.1
                reasons.append("P/E baixo (<15)")
            elif ratios["pe_ratio"] > 25:
                score -= 0.1
                reasons.append("P/E elevado (>25)")

        # ROE (alto é melhor)
        if ratios.get("return_on_equity", 0) > 0.2:  # 20%
            score += 0.1
            reasons.append("ROE >20%")
        elif ratios.get("return_on_equity", 0) < 0.1:
            score -= 0.1
            reasons.append("ROE <10%")

        # Dívida/Equity (baixo é melhor)
        if ratios.get("debt_to_equity", 0) < 0.5:
            score += 0.05
            reasons.append("Dívida controlada (<0.5)")
        elif ratios.get("debt_to_equity", 0) > 1.5:
            score -= 0.1
            reasons.append("Endividamento elevado (>1.5)")

        # Margem líquida (alta é melhor)
        if ratios.get("profit_margin", 0) > 0.15:
            score += 0.05
            reasons.append("Margem líquida >15%")
        elif ratios.get("profit_margin", 0) < 0.05:
            score -= 0.05
            reasons.append("Margem líquida <5%")

        # Beta (estabilidade)
        beta = ratios.get("beta", 1.0)
        if beta < 0.8:
            score += 0.05
            reasons.append("Beta baixo (<0.8) - menor volatilidade")
        elif beta > 1.5:
            score -= 0.05
            reasons.append("Beta elevado (>1.5) - maior volatilidade")

        # Normalizar score entre 0 e 1
        score = max(0.0, min(1.0, score))

        # Classificação
        if score > 0.6:
            label = "POSITIVO"
        elif score < 0.4:
            label = "NEGATIVO"
        else:
            label = "NEUTRAL"

        reason_text = ". ".join(reasons) if reasons else "Sem critérios significativos."

        return {
            "symbol": symbol,
            "fundamental_score": round(score, 2),
            "valuation_label": label,
            "reason": reason_text,
            "ratios": {k: round(v, 2) if isinstance(v, float) else v for k, v in ratios.items()}
        }

# Exemplo de teste rápido
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    fd = FundamentalData()
    score = fd.score_company("AAPL")
    print(score)

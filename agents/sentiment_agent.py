import os
import logging
import json
import re
from typing import Dict
from tavily import TavilyClient
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv
from config.settings import (
    SENTIMENT_MODEL,
    SENTIMENT_TEMPERATURE,
    SENTIMENT_MAX_RESULTS,
    SENTIMENT_FALLBACK_THRESHOLD
)

load_dotenv()
logger = logging.getLogger(__name__)

class SentimentAgent:
    def __init__(self):
        self.tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
        self.llm = ChatGroq(
            model=SENTIMENT_MODEL,
            temperature=SENTIMENT_TEMPERATURE,
            api_key=os.getenv("GROQ_API_KEY")
        )

    def analyze(self, symbol: str, company_name: str = None) -> Dict:
        query = f"{company_name or symbol} stock news"
        try:
            response = self.tavily.search(
                query=query,
                search_depth="advanced",
                max_results=SENTIMENT_MAX_RESULTS,
                include_domains=["reuters.com", "bloomberg.com", "cnbc.com", "wsj.com", "ft.com"]
            )

            results = response.get("results", [])
            if not results:
                return {
                    "symbol": symbol,
                    "sentiment_score": 0.0,
                    "sentiment_label": "NEUTRAL",
                    "reason": "Nenhuma notícia encontrada.",
                    "articles": []
                }

            articles_text = "\n\n".join([
                f"Título: {r['title']}\nResumo: {r.get('content', r.get('snippet', 'Sem resumo'))}"
                for r in results
            ])

            prompt = f"""
            Você é um analista de sentimentos financeiros. Analise as notícias abaixo sobre a empresa {company_name or symbol} (símbolo {symbol}).

            Notícias:
            {articles_text}

            Atribua um score de sentimento de -1.0 (extremamente negativo) a +1.0 (extremamente positivo) e classifique como POSITIVO, NEGATIVO ou NEUTRAL.
            Forneça uma justificação breve (máx 2 frases).

            Responda APENAS com um objeto JSON válido, sem texto adicional, seguindo exatamente este formato:
            {{
                "score": 0.0,
                "label": "POSITIVO",
                "reason": "justificação curta"
            }}
            """

            messages = [HumanMessage(content=prompt)]
            response_llm = self.llm.invoke(messages)
            content = response_llm.content.strip()

            # Tentar extrair JSON da resposta
            json_match = re.search(r'\{.*?\}', content, re.DOTALL)
            if json_match:
                try:
                    analysis = json.loads(json_match.group())
                    # Validar campos obrigatórios
                    if all(k in analysis for k in ("score", "label", "reason")):
                        return {
                            "symbol": symbol,
                            "sentiment_score": float(analysis["score"]),
                            "sentiment_label": analysis["label"],
                            "reason": analysis["reason"],
                            "articles": [{"title": r["title"], "url": r.get("url", "#")} for r in results]
                        }
                except Exception as e:
                    logger.warning(f"Erro ao fazer parse do JSON: {e}")

            # Se falhar, usar fallback
            logger.warning("Falha no parsing JSON, usando fallback lexical.")
            analysis = self._fallback_analysis(articles_text)
            return {
                "symbol": symbol,
                "sentiment_score": analysis["score"],
                "sentiment_label": analysis["label"],
                "reason": analysis["reason"] + " (fallback)",
                "articles": [{"title": r["title"], "url": r.get("url", "#")} for r in results]
            }

        except Exception as e:
            logger.error(f"Erro no agente de sentimento: {e}")
            return {
                "symbol": symbol,
                "sentiment_score": 0.0,
                "sentiment_label": "NEUTRAL",
                "reason": f"Erro na análise: {str(e)}",
                "articles": []
            }

    def _fallback_analysis(self, text: str) -> Dict:
        positive_words = ["positive", "bullish", "up", "gain", "profit", "growth", "rise", "higher", "beat", "strong", "surge", "rally"]
        negative_words = ["negative", "bearish", "down", "loss", "decline", "fall", "lower", "miss", "weak", "risk", "plunge", "drop"]

        text_lower = text.lower()
        pos_count = sum(word in text_lower for word in positive_words)
        neg_count = sum(word in text_lower for word in negative_words)

        total = pos_count + neg_count
        if total == 0:
            score = 0.0
            label = "NEUTRAL"
            reason = "Sem palavras-chave significativas."
        else:
            score = (pos_count - neg_count) / total
            threshold = SENTIMENT_FALLBACK_THRESHOLD
            if score > threshold:
                label = "POSITIVO"
            elif score < -threshold:
                label = "NEGATIVO"
            else:
                label = "NEUTRAL"
            reason = f"Análise por contagem: {pos_count} positivas, {neg_count} negativas."

        return {"score": round(score, 2), "label": label, "reason": reason}

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    agent = SentimentAgent()
    resultado = agent.analyze("AAPL", "Apple")
    print(resultado)

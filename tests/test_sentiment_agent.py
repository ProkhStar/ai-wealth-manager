from agents.sentiment_agent import SentimentAgent
import logging

logging.basicConfig(level=logging.INFO)

agent = SentimentAgent()
resultado = agent.analyze("AAPL", "Apple")

print("\n--- Análise de Sentimento ---")
print(f"Símbolo: {resultado['symbol']}")
print(f"Score: {resultado['sentiment_score']}")
print(f"Label: {resultado['sentiment_label']}")
print(f"Razão: {resultado['reason']}")
print("Artigos analisados:")
for i, artigo in enumerate(resultado.get('articles', []), 1):
    print(f"  {i}. {artigo['title']} - {artigo['url']}")

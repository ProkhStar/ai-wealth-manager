from agents.manager import ManagerAgent
import logging

logging.basicConfig(level=logging.INFO)

manager = ManagerAgent(tech_weight=0.6, sent_weight=0.4)
resultado = manager.analyze("AAPL", "Apple")

print("\n--- Decisão do Gestor ---")
print(f"Símbolo: {resultado['symbol']}")
print(f"Sinal: {resultado['signal']}")
print(f"Confiança: {resultado['confidence']}")
print(f"Razão: {resultado['reason']}")
print("\nDetalhes:")
for k, v in resultado['details'].items():
    print(f"  {k}: {v}")

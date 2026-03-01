import logging
from agents.technical_agent import generate_signal

logging.basicConfig(level=logging.INFO)

# Testar com AAPL (já temos dados)
sinal = generate_signal("AAPL")
print("\n--- Sinal do Agente Técnico ---")
print(f"Símbolo: {sinal['symbol']}")
print(f"Data: {sinal['timestamp']}")
print(f"Sinal: {sinal['signal']}")
print(f"Confiança: {sinal['confidence']}")
print(f"Razão: {sinal['reason']}")
print("Indicadores:")
for k, v in sinal['indicators'].items():
    print(f"  {k}: {v}")

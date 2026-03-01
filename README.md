# AI Wealth Manager

Sistema autónomo de gestão de investimentos que combina análise técnica, sentimento de notícias e gestão de risco para tomar decisões de trading em tempo real (paper trading) e realizar backtesting.

## 🚀 Funcionalidades

- **Pipeline de dados automático**: recolha de dados históricos e em tempo real de ações (via Alpha Vantage, Yahoo Finance, Alpaca) com fallback e armazenamento em SQLite.
- **Agente técnico**: geração de sinais com base em RSI e médias móveis (20 e 50 períodos).
- **Agente de sentimento**: análise de notícias recentes usando Tavily (pesquisa) e Groq (LLM) para classificar sentimento (positivo/negativo/neutro).
- **Agente gestor**: combina os sinais técnico e de sentimento com pesos configuráveis, produz uma decisão final (BUY/SELL/HOLD) e guarda cada decisão na base de dados (`decisions`).
- **Agente de risco**: verifica exposição por ativo (`MAX_POSITION_SIZE`), coloca ordens stop-loss e take-profit, cancela ordens abertas.
- **Integração com Alpaca**: execução de ordens em paper trading (suporte a ordens mercado/limite).
- **Orquestrador principal** (`main.py`): processa múltiplos símbolos (definidos em `config/symbols.py`) em loop, com atualização automática de dados.
- **Backtesting** (`backtesting/`): simulação da estratégia em dados históricos com custos de transação, slippage, stop-loss; cálculo de métricas (Sharpe, drawdown, retorno).
- **Dashboard interativo** (`dashboard.py`): visualização de preços, indicadores, posições abertas e histórico de decisões (via Streamlit).
- **Histórico de decisões**: todas as decisões do gestor são guardadas em SQLite para análise posterior.

## 📁 Estrutura do Projeto
ai-wealth-manager/
├── agents/ # Lógica dos agentes
│ ├── technical_agent.py # Sinais técnicos (RSI, médias)
│ ├── sentiment_agent.py # Análise de sentimento (Tavily+Groq)
│ ├── manager.py # Combina sinais e guarda decisões
│ ├── risk_agent.py # Gestão de risco (stop-loss, exposição)
│ └── ...
├── backtesting/ # Módulo de backtest
│ ├── engine.py # Motor de simulação
│ └── metrics.py # Cálculo de métricas
├── config/ # Configurações centralizadas
│ ├── settings.py # Carrega variáveis de ambiente
│ └── symbols.py # Lista de ativos e nomes de empresas
├── data/ # Base de dados SQLite (criada automaticamente)
├── docs/ # Documentação adicional (ex: DECISIONS.md)
├── logs/ # Logs de execução
├── scripts/ # Utilitários pontuais
│ ├── bulk_update.py # Atualização forçada de dados para todos os símbolos
│ └── ...
├── tests/ # Testes unitários (pytest)
├── tools/ # Infraestrutura e acesso a dados
│ ├── broker_api.py # Interface com Alpaca
│ ├── database.py # Abstração SQLite (tabelas prices, decisions)
│ ├── market_data.py # Recolha de dados (Alpha Vantage, Yahoo)
│ └── data_manager.py # Garante dados suficientes para um símbolo
├── .env # Variáveis de ambiente (chaves, configurações)
├── .gitignore
├── dashboard.py # Interface Streamlit
├── main.py # Orquestrador principal (trading real-time)
├── README.md # Este ficheiro
├── requirements.txt # Dependências (sem versões fixas)
├── requirements.frozen.txt # Dependências com versões congeladas
└── run_backtest.py # Exemplo de execução de backtest

text

## ⚙️ Configuração Inicial

1. **Clonar o repositório** (se aplicável) ou criar a estrutura acima.
2. **Criar e ativar ambiente virtual** (Python 3.11+):
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   .\venv\Scripts\activate   # Windows
Instalar dependências:

bash
pip install -r requirements.txt
Configurar variáveis de ambiente no ficheiro .env (ver exemplo abaixo).

Inicializar a base de dados (as tabelas são criadas automaticamente na primeira execução).

Exemplo de .env
ini
ENV=development
DATABASE_URL=sqlite:///data/market_data.db

# Chaves de API
ALPHA_VANTAGE_API_KEY=your_key
ALPACA_API_KEY=your_key
ALPACA_SECRET_KEY=your_secret
TAVILY_API_KEY=your_key
GROQ_API_KEY=your_key

# Parâmetros de trading
MAX_POSITION_SIZE=0.05
STOP_LOSS_PCT=0.05
TECHNICAL_DAYS_BACK=60

LOG_LEVEL=INFO
▶️ Como Executar
Trading em tempo real (paper trading)
bash
python main.py              # uma iteração
python main.py loop         # loop contínuo (intervalo padrão: 1 hora)
Dashboard
bash
streamlit run dashboard.py
Backtesting
Editar run_backtest.py para escolher símbolo e período, depois:

bash
python run_backtest.py
Atualização manual de dados
bash
python scripts/bulk_update.py
📊 Interpretação dos Resultados
Decisões guardadas na tabela decisions podem ser consultadas com:

python
from tools.database import get_decisions
df = get_decisions(symbol='AAPL', limit=20)
print(df)
Métricas de backtest incluem retorno total, Sharpe, máximo drawdown e número de trades.

Dashboard mostra gráficos de candlestick com médias, RSI, posições atuais e (futuramente) histórico de decisões.

🔧 Personalização e Expansão
Adicionar novo ativo: editar config/symbols.py – adicionar símbolo a SYMBOLS e, opcionalmente, nome da empresa a COMPANY_NAMES. O sistema tratará de obter dados automaticamente.

Ajustar pesos do gestor: modificar tech_weight e sent_weight no ManagerAgent (ou torná-los configuráveis via .env).

Mudar limiares de sinal: no manager.py, ajustar os valores em _value_to_signal().

Nova fonte de dados: implementar função em tools/market_data.py e adicionar à lista de prioridades.

Backtesting com sentimento: atualmente desativado por falta de dados históricos; poder-se-ia integrar um proxy (ex: baseado em preço/volume).

🧪 Testes
Executar todos os testes:

bash
pytest tests/ -v
📝 Registo de Decisões de Arquitetura
Ver docs/DECISIONS.md para um histórico das principais escolhas e motivações.

🛠️ Dependências Principais
python-dotenv, requests

pandas, numpy, matplotlib

sqlalchemy, chromadb

langchain, langchain-groq, langchain-tavily

tavily-python

alpaca-py

yfinance, ccxt

streamlit, plotly

pytest, black

📌 Notas Importantes
A API da Alpha Vantage tem limite de 5 chamadas por minuto; o sistema respeita intervalos mínimos de atualização.

O sentimento é calculado com base em notícias atuais; no backtest é desativado para evitar anacronismos.

O paper trading da Alpaca começa com saldo simulado de $100.000.

🤝 Como Contribuir
Fork o projeto (se aplicável).

Crie uma branch para a sua feature (git checkout -b feature/nova-funcionalidade).

Faça commit das alterações com mensagens claras.

Atualize a documentação e os testes.

Abra um Pull Request.
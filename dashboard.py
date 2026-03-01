import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from tools.broker_api import AlpacaBroker
from tools.database import get_prices
from agents.technical_agent import generate_signal
from config.symbols import SYMBOLS, COMPANY_NAMES
import logging

logging.basicConfig(level=logging.ERROR)

st.set_page_config(page_title="AI Wealth Manager", layout="wide")
st.title("📈 AI Wealth Manager - Dashboard")

# Sidebar com seleção de ativo
selected_symbol = st.sidebar.selectbox("Escolha o ativo", SYMBOLS)

# Abas
tab1, tab2, tab3 = st.tabs(["📊 Preços e Indicadores", "📋 Posições", "📜 Histórico de Decisões"])

with tab1:
    st.header(f"Análise Técnica - {selected_symbol}")

    df = get_prices(selected_symbol)
    if df.empty:
        st.warning("Sem dados para este símbolo.")
    else:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        df.sort_index(inplace=True)

        # RSI
        delta = df['close'].diff()
        gain = delta.where(delta > 0, 0).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))

        # Médias
        df['ma_20'] = df['close'].rolling(20).mean()
        df['ma_50'] = df['close'].rolling(50).mean()

        fig = go.Figure(data=[go.Candlestick(x=df.index,
                                              open=df['open'],
                                              high=df['high'],
                                              low=df['low'],
                                              close=df['close'],
                                              name='Preço')])
        fig.add_trace(go.Scatter(x=df.index, y=df['ma_20'], line=dict(color='orange', width=1), name='MA20'))
        fig.add_trace(go.Scatter(x=df.index, y=df['ma_50'], line=dict(color='purple', width=1), name='MA50'))
        fig.update_layout(height=500, title=f"{selected_symbol} - Preço e Médias")
        st.plotly_chart(fig, use_container_width=True)

        fig_rsi = go.Figure(data=[go.Scatter(x=df.index, y=df['rsi'], line=dict(color='blue'))])
        fig_rsi.add_hline(y=70, line_dash="dash", line_color="red")
        fig_rsi.add_hline(y=30, line_dash="dash", line_color="green")
        fig_rsi.update_layout(height=200, title="RSI (14)")
        st.plotly_chart(fig_rsi, use_container_width=True)

        sinal = generate_signal(selected_symbol)
        st.metric("Último sinal", sinal['signal'], delta=sinal['confidence'], delta_color="normal")
        st.caption(sinal['reason'])

with tab2:
    st.header("Posições Abertas")
    try:
        broker = AlpacaBroker(paper=True)
        positions = broker.get_positions()
        if positions:
            pos_data = []
            for p in positions:
                pos_data.append({
                    "Símbolo": p.symbol,
                    "Quantidade": float(p.qty),
                    "Preço médio": float(p.avg_entry_price),
                    "Preço atual": float(p.current_price),
                    "P/L (%)": float(p.unrealized_plpc) * 100,
                    "Valor": float(p.market_value)
                })
            df_pos = pd.DataFrame(pos_data)
            st.dataframe(df_pos, use_container_width=True)
            total_pl = sum(float(p.unrealized_pl) for p in positions)
            st.metric("P/L não realizado", f"${total_pl:.2f}")
        else:
            st.info("Nenhuma posição aberta.")
    except Exception as e:
        st.error(f"Erro ao carregar posições: {e}")

with tab3:
    st.header("Histórico de Decisões (últimas 10)")
    st.info("Funcionalidade em desenvolvimento: será guardado no ChromaDB.")

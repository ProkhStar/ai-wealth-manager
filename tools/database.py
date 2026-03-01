import sqlite3
import pandas as pd
from typing import Optional, Dict, List
from config.settings import DATABASE_URL
import logging
import json
import datetime

logger = logging.getLogger(__name__)

def get_connection():
    db_path = DATABASE_URL.replace("sqlite:///", "")
    return sqlite3.connect(db_path)

def init_database():
    """Cria as tabelas se não existirem."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            timestamp DATETIME NOT NULL,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume INTEGER,
            source TEXT,
            UNIQUE(symbol, timestamp)
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_symbol_timestamp ON prices(symbol, timestamp);")
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME NOT NULL,
            symbol TEXT NOT NULL,
            signal TEXT NOT NULL,
            confidence REAL NOT NULL,
            reason TEXT,
            price_at_decision REAL,
            tech_signal TEXT,
            tech_confidence REAL,
            sent_score REAL,
            sent_label TEXT,
            combined_value REAL,
            weights_tech REAL,
            weights_sent REAL,
            portfolio_value REAL,
            executed BOOLEAN DEFAULT 0,
            metadata TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_decisions_symbol ON decisions(symbol);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_decisions_timestamp ON decisions(timestamp);")
    
    conn.commit()
    conn.close()
    logger.info("Base de dados inicializada com sucesso.")

def insert_price(symbol: str, timestamp, open, high, low, close, volume, source: str = "alpaca"):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT OR REPLACE INTO prices (symbol, timestamp, open, high, low, close, volume, source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (symbol, timestamp, open, high, low, close, volume, source))
        conn.commit()
    except Exception as e:
        logger.error(f"Erro ao inserir preço: {e}")
    finally:
        conn.close()

def get_prices(symbol: str, start_date=None, end_date=None) -> pd.DataFrame:
    conn = get_connection()
    query = "SELECT timestamp, open, high, low, close, volume FROM prices WHERE symbol = ?"
    params = [symbol]
    if start_date:
        query += " AND timestamp >= ?"
        params.append(start_date)
    if end_date:
        query += " AND timestamp <= ?"
        params.append(end_date)
    query += " ORDER BY timestamp"
    df = pd.read_sql_query(query, conn, params=params, parse_dates=["timestamp"])
    conn.close()
    return df

def insert_decision(decision: Dict):
    """Insere uma decisão na tabela decisions, convertendo timestamps para string."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Extrair e converter timestamp
        ts = decision.get("timestamp")
        if ts is None:
            ts = datetime.datetime.now()
        elif isinstance(ts, (pd.Timestamp, datetime.datetime)):
            ts = ts.strftime('%Y-%m-%d %H:%M:%S')
        elif pd.isna(ts):  # NaT
            ts = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        else:
            ts = str(ts)

        symbol = decision.get("symbol")
        signal = decision.get("signal")
        confidence = decision.get("confidence")
        reason = decision.get("reason")
        price = decision.get("price_at_decision")
        
        details = decision.get("details", {})
        tech = details.get("technical", {})
        sent = details.get("sentiment", {})
        combined_value = details.get("combined_value")
        weights = details.get("weights", {})
        
        metadata = {}
        if "indicators" in tech:
            metadata["indicators"] = tech["indicators"]
        metadata_str = json.dumps(metadata) if metadata else None
        
        cursor.execute("""
            INSERT INTO decisions (
                timestamp, symbol, signal, confidence, reason, price_at_decision,
                tech_signal, tech_confidence, sent_score, sent_label,
                combined_value, weights_tech, weights_sent,
                metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ts, symbol, signal, confidence, reason, price,
            tech.get("signal"), tech.get("confidence"),
            sent.get("sentiment_score"), sent.get("sentiment_label"),
            combined_value,
            weights.get("tech"), weights.get("sent"),
            metadata_str
        ))
        conn.commit()
    except Exception as e:
        logger.error(f"Erro ao inserir decisão: {e}")
    finally:
        conn.close()

def get_decisions(symbol: Optional[str] = None, limit: int = 100) -> pd.DataFrame:
    """Retorna as últimas decisões, opcionalmente filtradas por símbolo."""
    conn = get_connection()
    query = "SELECT * FROM decisions"
    params = []
    if symbol:
        query += " WHERE symbol = ?"
        params.append(symbol)
    query += " ORDER BY timestamp DESC LIMIT ?"
    params.append(limit)
    
    df = pd.read_sql_query(query, conn, params=params, parse_dates=["timestamp"])
    conn.close()
    return df

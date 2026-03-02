import requests
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

class DataFetcher:
    def __init__(self, alpha_vantage_key=None):
        self.alpha_key = alpha_vantage_key
        self.base_url = "https://www.alphavantage.co/query"
    
    def get_forex_data(self, from_symbol, to_symbol, interval='5min'):
        """Obtener datos forex de Alpha Vantage (GRATIS)"""
        if not self.alpha_key:
            return self._get_yahoo_forex(from_symbol, to_symbol)
            
        function = f"FX_INTRADAY" if interval in ['1min', '5min', '15min', '30min', '60min'] else "FX_DAILY"
        
        params = {
            'function': function,
            'from_symbol': from_symbol,
            'to_symbol': to_symbol,
            'interval': interval,
            'apikey': self.alpha_key,
            'outputsize': 'compact'
        }
        
        try:
            response = requests.get(self.base_url, params=params)
            data = response.json()
            
            # Parsear respuesta
            time_series_key = [k for k in data.keys() if 'Time Series' in k][0]
            df = pd.DataFrame.from_dict(data[time_series_key], orient='index')
            df = df.rename(columns=lambda x: x.split('. ')[1])
            df = df.astype(float)
            df.index = pd.to_datetime(df.index)
            df = df.sort_index()
            
            return df
            
        except Exception as e:
            print(f"Alpha Vantage error: {e}, usando Yahoo Finance...")
            return self._get_yahoo_forex(from_symbol, to_symbol)
    
    def _get_yahoo_forex(self, from_symbol, to_symbol):
        """Backup usando Yahoo Finance (sin API key)"""
        symbol = f"{from_symbol}{to_symbol}=X"
        ticker = yf.Ticker(symbol)
        
        # Obtener datos de 5 días con intervalo de 5 minutos
        df = ticker.history(period="5d", interval="5m")
        
        if df.empty:
            # Intentar con formato alternativo
            symbol = f"{from_symbol}=X"
            ticker = yf.Ticker(symbol)
            df = ticker.history(period="5d", interval="5m")
            
        return df
    
    def get_gold_data(self):
        """Obtener datos del oro (XAU/USD)"""
        # Usar Yahoo Finance para oro
        ticker = yf.Ticker("GC=F")  # Futuros de oro
        df = ticker.history(period="5d", interval="5m")
        
        if df.empty:
            # Alternativa: XAU/USD via forex
            return self._get_yahoo_forex('XAU', 'USD')
        return df
    
    def get_current_price(self, pair_code):
        """Obtener precio actual para un par específico"""
        pair_config = {
            'EURUSD': ('EUR', 'USD'),
            'USDJPY': ('USD', 'JPY'),
            'GBPUSD': ('GBP', 'USD'),
            'USDCHF': ('USD', 'CHF'),
            'USDCAD': ('USD', 'CAD'),
            'AUDUSD': ('AUD', 'USD'),
            'NZDUSD': ('NZD', 'USD'),
            'XAUUSD': ('XAU', 'USD')
        }
        
        if pair_code == 'XAUUSD':
            df = self.get_gold_data()
        else:
            from_sym, to_sym = pair_config[pair_code]
            df = self.get_forex_data(from_sym, to_sym)
        
        if not df.empty:
            return {
                'price': float(df['close'].iloc[-1]),
                'open': float(df['open'].iloc[-1]),
                'high': float(df['high'].iloc[-1]),
                'low': float(df['low'].iloc[-1]),
                'volume': float(df['volume'].iloc[-1]) if 'volume' in df.columns else 0,
                'timestamp': df.index[-1]
            }
        return None
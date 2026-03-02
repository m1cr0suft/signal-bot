import pandas as pd
import numpy as np
from scipy import stats

class TechnicalAnalyzer:
    def __init__(self, df):
        self.df = df.copy()
        self.signals = {}
    
    def add_indicators(self):
        """Calcular todos los indicadores técnicos"""
        # Medias Móviles
        self.df['SMA_20'] = self.df['close'].rolling(window=20).mean()
        self.df['SMA_50'] = self.df['close'].rolling(window=50).mean()
        self.df['EMA_12'] = self.df['close'].ewm(span=12).mean()
        self.df['EMA_26'] = self.df['close'].ewm(span=26).mean()
        
        # MACD
        self.df['MACD'] = self.df['EMA_12'] - self.df['EMA_26']
        self.df['MACD_Signal'] = self.df['MACD'].ewm(span=9).mean()
        self.df['MACD_Hist'] = self.df['MACD'] - self.df['MACD_Signal']
        
        # RSI
        delta = self.df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        self.df['RSI'] = 100 - (100 / (1 + rs))
        
        # Bandas de Bollinger
        self.df['BB_Middle'] = self.df['close'].rolling(window=20).mean()
        bb_std = self.df['close'].rolling(window=20).std()
        self.df['BB_Upper'] = self.df['BB_Middle'] + (bb_std * 2)
        self.df['BB_Lower'] = self.df['BB_Middle'] - (bb_std * 2)
        
        # Estocástico
        low_min = self.df['low'].rolling(window=14).min()
        high_max = self.df['high'].rolling(window=14).max()
        self.df['Stoch_K'] = 100 * ((self.df['close'] - low_min) / (high_max - low_min))
        self.df['Stoch_D'] = self.df['Stoch_K'].rolling(window=3).mean()
        
        # ATR (Average True Range)
        tr1 = self.df['high'] - self.df['low']
        tr2 = abs(self.df['high'] - self.df['close'].shift())
        tr3 = abs(self.df['low'] - self.df['close'].shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        self.df['ATR'] = tr.rolling(window=14).mean()
        
        # Volumen relativo
        if 'volume' in self.df.columns:
            self.df['Vol_SMA'] = self.df['volume'].rolling(window=20).mean()
            self.df['Vol_Ratio'] = self.df['volume'] / self.df['Vol_SMA']
        
        return self.df
    
    def generate_signals(self):
        """Generar señales de trading basadas en múltiples indicadores"""
        if len(self.df) < 50:
            return {'error': 'Datos insuficientes para análisis'}
        
        last = self.df.iloc[-1]
        prev = self.df.iloc[-2]
        
        signals = []
        confidence = 0
        reasons = []
        
        # 1. Cruce de Medias Móviles
        if last['SMA_20'] > last['SMA_50'] and prev['SMA_20'] <= prev['SMA_50']:
            signals.append('BUY')
            confidence += 25
            reasons.append("✅ Cruce alcista SMA20/SMA50 (Golden Cross)")
        elif last['SMA_20'] < last['SMA_50'] and prev['SMA_20'] >= prev['SMA_50']:
            signals.append('SELL')
            confidence += 25
            reasons.append("🔴 Cruce bajista SMA20/SMA50 (Death Cross)")
        
        # 2. MACD
        if last['MACD'] > last['MACD_Signal'] and prev['MACD'] <= prev['MACD_Signal']:
            signals.append('BUY')
            confidence += 20
            reasons.append("✅ MACD cruzó al alza")
        elif last['MACD'] < last['MACD_Signal'] and prev['MACD'] >= prev['MACD_Signal']:
            signals.append('SELL')
            confidence += 20
            reasons.append("🔴 MACD cruzó a la baja")
        
        # 3. RSI
        if last['RSI'] < 30:
            signals.append('BUY')
            confidence += 15
            reasons.append(f"✅ RSI sobrevendido ({last['RSI']:.1f})")
        elif last['RSI'] > 70:
            signals.append('SELL')
            confidence += 15
            reasons.append(f"🔴 RSI sobrecomprado ({last['RSI']:.1f})")
        
        # 4. Bandas de Bollinger
        if last['close'] < last['BB_Lower']:
            signals.append('BUY')
            confidence += 15
            reasons.append("✅ Precio tocó banda inferior (sobrevendido)")
        elif last['close'] > last['BB_Upper']:
            signals.append('SELL')
            confidence += 15
            reasons.append("🔴 Precio tocó banda superior (sobrecomprado)")
        
        # 5. Tendencia general
        price_trend = (last['close'] - self.df['close'].iloc[-20]) / self.df['close'].iloc[-20] * 100
        if price_trend > 2:
            trend_signal = 'BUY'
        elif price_trend < -2:
            trend_signal = 'SELL'
        else:
            trend_signal = 'NEUTRAL'
        
        # Decisión final
        buy_count = signals.count('BUY')
        sell_count = signals.count('SELL')
        
        if buy_count > sell_count and buy_count >= 2:
            final_signal = 'COMPRAR (BUY)'
            direction = 'LONG'
            entry = last['close']
            stop_loss = entry - (last['ATR'] * 1.5)
            take_profit = entry + (last['ATR'] * 3)
        elif sell_count > buy_count and sell_count >= 2:
            final_signal = 'VENDER (SELL)'
            direction = 'SHORT'
            entry = last['close']
            stop_loss = entry + (last['ATR'] * 1.5)
            take_profit = entry - (last['ATR'] * 3)
        else:
            final_signal = 'NEUTRAL / ESPERAR'
            direction = 'NEUTRAL'
            entry = last['close']
            stop_loss = None
            take_profit = None
        
        # Calcular fuerza de la señal
        signal_strength = min(confidence, 100)
        
        return {
            'signal': final_signal,
            'direction': direction,
            'strength': signal_strength,
            'current_price': round(last['close'], 5),
            'entry_price': round(entry, 5),
            'stop_loss': round(stop_loss, 5) if stop_loss else None,
            'take_profit': round(take_profit, 5) if take_profit else None,
            'rsi': round(last['RSI'], 2),
            'macd': round(last['MACD'], 5),
            'atr': round(last['ATR'], 5),
            'trend_20_periods': round(price_trend, 2),
            'reasons': reasons,
            'timestamp': last.name if hasattr(last, 'name') else datetime.now()
        }
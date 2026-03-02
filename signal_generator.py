from data_fetcher import DataFetcher
from technical_analysis import TechnicalAnalyzer
from datetime import datetime
import time

class TradingSignalGenerator:
    def __init__(self, api_key=None):
        self.fetcher = DataFetcher(api_key)
        self.last_signals = {}
    
    def analyze_pair(self, pair_code):
        """Analizar un par específico y generar señal"""
        print(f"Analizando {pair_code}...")
        
        # Obtener datos
        price_data = self.fetcher.get_current_price(pair_code)
        
        if price_data is None:
            return {'error': f'No se pudieron obtener datos para {pair_code}'}
        
        # Obtener histórico completo para análisis
        if pair_code == 'XAUUSD':
            df = self.fetcher.get_gold_data()
        else:
            from_sym = pair_code[:3]
            to_sym = pair_code[3:]
            df = self.fetcher.get_forex_data(from_sym, to_sym)
        
        if df is None or df.empty:
            return {'error': f'Datos históricos no disponibles para {pair_code}'}
        
        # Análisis técnico
        analyzer = TechnicalAnalyzer(df)
        analyzer.add_indicators()
        signal_data = analyzer.generate_signals()
        
        signal_data['pair'] = pair_code
        signal_data['price_data'] = price_data
        
        # Guardar última señal
        self.last_signals[pair_code] = signal_data
        
        return signal_data
    
    def analyze_all_pairs(self):
        """Analizar todos los pares configurados"""
        from config import PAIRS
        
        results = {}
        for pair_code in PAIRS.keys():
            try:
                results[pair_code] = self.analyze_pair(pair_code)
                time.sleep(12)  # Respetar límites de API gratuita (5 llamadas/minuto)
            except Exception as e:
                results[pair_code] = {'error': str(e)}
        
        return results
    
    def format_signal_message(self, signal_data):
        """Formatear señal para Telegram"""
        if 'error' in signal_data:
            return f"⚠️ Error en {signal_data.get('pair', 'Unknown')}: {signal_data['error']}"
        
        pair = signal_data['pair']
        price = signal_data['current_price']
        signal = signal_data['signal']
        strength = signal_data['strength']
        
        # Emojis según señal
        if 'COMPRAR' in signal:
            emoji = "🟢🚀"
            color = "🟢"
        elif 'VENDER' in signal:
            emoji = "🔴📉"
            color = "🔴"
        else:
            emoji = "⚪⏳"
            color = "⚪"
        
        # Barra de fuerza
        strength_bar = "█" * int(strength/10) + "░" * (10 - int(strength/10))
        
        message = f"""
{emoji} *SEÑAL DE TRADING* {emoji}

*Par:* `{pair}`
*Señal:* {color} *{signal}* {color}
*Fuerza:* {strength_bar} ({strength}%)

💰 *Precio Actual:* `{price}`
🎯 *Entrada Sugerida:* `{signal_data['entry_price']}`
🛑 *Stop Loss:* `{signal_data['stop_loss'] or 'N/A'}`
✅ *Take Profit:* `{signal_data['take_profit'] or 'N/A'}`

📊 *Indicadores:*
• RSI: {signal_data['rsi']}
• MACD: {signal_data['macd']}
• ATR: {signal_data['atr']}
• Tendencia 20p: {signal_data['trend_20_periods']}%

📝 *Razones:*
"""
        for reason in signal_data['reasons']:
            message += f"{reason}\n"
        
        message += f"\n⏰ `{signal_data['timestamp']}`"
        message += "\n⚠️ *Disclaimer:* Esta es una señal generada por algoritmo. Opera bajo tu propio riesgo."
        
        return message
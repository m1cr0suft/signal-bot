# CONFIGURACIÓN - REEMPLAZA CON TUS CLAVES REALES
TELEGRAM_BOT_TOKEN = "8515545746:AAHlh8V3a33MlTKHwGafkDa-5VgPQJfteks"
ALPHA_VANTAGE_API_KEY = "KWVWQEQEGE0EENR9"  # gratis en alphavantage.co

# PARES CONFIGURADOS
PAIRS = {
    'EURUSD': {'symbol': 'EURUSD', 'type': 'forex', 'pip': 0.0001},
    'USDJPY': {'symbol': 'USDJPY', 'type': 'forex', 'pip': 0.01},
    'GBPUSD': {'symbol': 'GBPUSD', 'type': 'forex', 'pip': 0.0001},
    'USDCHF': {'symbol': 'USDCHF', 'type': 'forex', 'pip': 0.0001},
    'USDCAD': {'symbol': 'USDCAD', 'type': 'forex', 'pip': 0.0001},
    'AUDUSD': {'symbol': 'AUDUSD', 'type': 'forex', 'pip': 0.0001},
    'NZDUSD': {'symbol': 'NZDUSD', 'type': 'forex', 'pip': 0.0001},
    'XAUUSD': {'symbol': 'XAUUSD', 'type': 'commodity', 'pip': 0.01}  # Oro
}

# INTERVALOS DE ANÁLISIS
TIMEFRAMES = ['1min', '5min', '15min', '1h', '4h', '1d']
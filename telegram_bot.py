import logging
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, JobQueue
from signal_generator import TradingSignalGenerator
from config import TELEGRAM_BOT_TOKEN, PAIRS

# Configurar logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TradingTelegramBot:
    def __init__(self):
        self.token = TELEGRAM_BOT_TOKEN
        self.signal_generator = TradingSignalGenerator()  # Añade tu API key si tienes
        self.user_subscriptions = set()  # Usuarios suscritos a alertas automáticas
        
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /start"""
        user = update.effective_user
        welcome_text = f"""
👋 ¡Hola {user.first_name}! 

🤖 *Bot de Señales de Trading Forex & Oro*

Comandos disponibles:
📊 /señal [PAR] - Análisis de un par específico
📈 /todos - Análisis de todos los pares
💰 /precio [PAR] - Precio actual
🔔 /suscribir - Alertas automáticas cada 15 min
❌ /baja - Cancelar suscripción
📋 /pares - Lista de pares disponibles
❓ /ayuda - Información de ayuda

*Pares disponibles:* EUR/USD, USD/JPY, GBP/USD, USD/CHF, USD/CAD, AUD/USD, NZD/USD, XAU/USD (Oro)
        """
        
        keyboard = [
            [InlineKeyboardButton("📊 Análisis EUR/USD", callback_data='EURUSD')],
            [InlineKeyboardButton("🥇 Análisis Oro (XAU/USD)", callback_data='XAUUSD')],
            [InlineKeyboardButton("📈 Todos los Pares", callback_data='ALL')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(welcome_text, parse_mode='Markdown', reply_markup=reply_markup)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /ayuda"""
        help_text = """
*📖 GUÍA DE USO*

Este bot utiliza análisis técnico avanzado:
• Medias Móviles (SMA/EMA)
• MACD
• RSI (Índice de Fuerza Relativa)
• Bandas de Bollinger
• Estocástico
• ATR (Average True Range)

*Interpretación de señales:*
🟢 COMPRAR (BUY) - Abrir posición larga
🔴 VENDER (SELL) - Abrir posición corta
⚪ NEUTRAL - Esperar mejor entrada

*Gestión de riesgo incluida:*
• Stop Loss calculado por ATR
• Take Profit 1:2 ratio
        """
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def get_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /precio"""
        args = context.args
        if not args:
            pairs_list = ", ".join([f"`{p}`" for p in PAIRS.keys()])
            await update.message.reply_text(f"Uso: /precio [PAR]\nEjemplo: /precio EURUSD\n\nPares: {pairs_list}", parse_mode='Markdown')
            return
        
        pair = args[0].upper()
        if pair not in PAIRS:
            await update.message.reply_text(f"❌ Par no válido. Usa: {', '.join(PAIRS.keys())}")
            return
        
        await update.message.reply_text(f"⏳ Obteniendo precio de {pair}...")
        
        try:
            price_data = self.signal_generator.fetcher.get_current_price(pair)
            if price_data:
                message = f"""
💰 *{pair}* - Precio Actual

• *Bid:* `{price_data['price']}`
• *Open:* `{price_data['open']}`
• *High:* `{price_data['high']}`
• *Low:* `{price_data['low']}`
• *Volumen:* `{price_data['volume']}`
• *Hora:* `{price_data['timestamp']}`
                """
                await update.message.reply_text(message, parse_mode='Markdown')
            else:
                await update.message.reply_text("❌ No se pudo obtener el precio")
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def get_signal(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /señal"""
        args = context.args
        if not args:
            await update.message.reply_text("Uso: /señal [PAR]\nEjemplo: /señal EURUSD")
            return
        
        pair = args[0].upper()
        if pair not in PAIRS:
            await update.message.reply_text(f"❌ Par no válido. Usa: {', '.join(PAIRS.keys())}")
            return
        
        await update.message.reply_text(f"⏳ Analizando {pair}... Esto puede tomar unos segundos.")
        
        try:
            signal_data = self.signal_generator.analyze_pair(pair)
            message = self.signal_generator.format_signal_message(signal_data)
            await update.message.reply_text(message, parse_mode='Markdown')
        except Exception as e:
            await update.message.reply_text(f"❌ Error en análisis: {str(e)}")
    
    async def get_all_signals(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /todos"""
        await update.message.reply_text("⏳ Analizando todos los pares... (esto tomará ~2 minutos)")
        
        try:
            results = self.signal_generator.analyze_all_pairs()
            
            for pair, data in results.items():
                if 'error' not in data:
                    message = self.signal_generator.format_signal_message(data)
                    await update.message.reply_text(message, parse_mode='Markdown')
                    await asyncio.sleep(1)  # Evitar flood
                else:
                    await update.message.reply_text(f"⚠️ {pair}: {data['error']}")
                    
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def list_pairs(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /pares"""
        pairs_text = "*PARES DISPONIBLES:*\n\n"
        for code, info in PAIRS.items():
            pairs_text += f"• `{code}` - {info['type'].upper()}\n"
        
        pairs_text += "\n💡 Usa `/señal [CODIGO]` para analizar"
        await update.message.reply_text(pairs_text, parse_mode='Markdown')
    
    async def subscribe(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Suscribirse a alertas automáticas"""
        user_id = update.effective_user.id
        self.user_subscriptions.add(user_id)
        await update.message.reply_text("✅ *Suscrito a alertas automáticas*\nRecibirás señales cada 15 minutos si hay cambios significativos.", parse_mode='Markdown')
    
    async def unsubscribe(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Cancelar suscripción"""
        user_id = update.effective_user.id
        self.user_subscriptions.discard(user_id)
        await update.message.reply_text("❌ Suscripción cancelada")
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Manejar botones inline"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        
        if data in PAIRS:
            await query.edit_message_text(f"⏳ Analizando {data}...")
            try:
                signal_data = self.signal_generator.analyze_pair(data)
                message = self.signal_generator.format_signal_message(signal_data)
                await query.edit_message_text(message, parse_mode='Markdown')
            except Exception as e:
                await query.edit_message_text(f"❌ Error: {str(e)}")
        
        elif data == 'ALL':
            await query.edit_message_text("⏳ Analizando todos los pares...")
            try:
                results = self.signal_generator.analyze_all_pairs()
                for pair, signal_data in results.items():
                    if 'error' not in signal_data:
                        message = self.signal_generator.format_signal_message(signal_data)
                        await context.bot.send_message(
                            chat_id=update.effective_chat.id,
                            text=message,
                            parse_mode='Markdown'
                        )
                        await asyncio.sleep(1)
            except Exception as e:
                await query.edit_message_text(f"❌ Error: {str(e)}")
    
    async def scheduled_signals(self, context: ContextTypes.DEFAULT_TYPE):
        """Enviar señales automáticas a suscriptores"""
        if not self.user_subscriptions:
            return
        
        try:
            # Analizar solo pares con alta volatilidad o cambios
            for pair in ['EURUSD', 'XAUUSD', 'GBPUSD']:  # Principales
                signal_data = self.signal_generator.analyze_pair(pair)
                
                # Solo enviar si la fuerza es > 70%
                if signal_data.get('strength', 0) > 70:
                    message = self.signal_generator.format_signal_message(signal_data)
                    message = "🔔 *ALERTA AUTOMÁTICA*\n" + message
                    
                    for user_id in self.user_subscriptions:
                        try:
                            await context.bot.send_message(
                                chat_id=user_id,
                                text=message,
                                parse_mode='Markdown'
                            )
                        except Exception as e:
                            logger.error(f"Error enviando a {user_id}: {e}")
                            
                await asyncio.sleep(12)  # Rate limiting
                
        except Exception as e:
            logger.error(f"Error en scheduled_signals: {e}")
    
    def run(self):
        """Iniciar el bot"""
        application = Application.builder().token(self.token).build()
        
        # Handlers de comandos
        application.add_handler(CommandHandler("start", self.start))
        application.add_handler(CommandHandler("ayuda", self.help_command))
        application.add_handler(CommandHandler("precio", self.get_price))
        application.add_handler(CommandHandler("señal", self.get_signal))
        application.add_handler(CommandHandler("todos", self.get_all_signals))
        application.add_handler(CommandHandler("pares", self.list_pairs))
        application.add_handler(CommandHandler("suscribir", self.subscribe))
        application.add_handler(CommandHandler("baja", self.unsubscribe))
        
        # Callbacks de botones
        application.add_handler(CallbackQueryHandler(self.button_callback))
        
        # Job programado (cada 15 minutos)
        job_queue = application.job_queue
        job_queue.run_repeating(self.scheduled_signals, interval=900, first=10)
        
        print("🤖 Bot iniciado. Presiona Ctrl+C para detener.")
        application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    bot = TradingTelegramBot()
    bot.run()
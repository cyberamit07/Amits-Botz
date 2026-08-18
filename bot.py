import telebot
from telebot import types
import logging
import asyncio
from datetime import datetime
import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import BOT_TOKEN, ADMIN_ID, EMOJIS, DEVELOPER
from database import Database
from converter import Converter
from admin import AdminPanel

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Initialize bot
bot = telebot.TeleBot(BOT_TOKEN, parse_mode='HTML')

# Initialize database and components
db = Database()
converter = Converter(db)
admin_panel = AdminPanel(bot, db)

# Global lock for processing
process_lock = asyncio.Lock()

def format_emoji(emoji_id, text=""):
    return f'<tg-emoji emoji-id="{emoji_id}">{text}</tg-emoji>'

@bot.message_handler(commands=['start'])
def handle_start(message):
    user = message.from_user
    db.get_or_create_user(
        user.id,
        user.username,
        user.first_name,
        user.last_name
    )
    
    heading_emoji = format_emoji(EMOJIS['HEADING'])
    ton_emoji = format_emoji(EMOJIS['TON'])
    usdt_emoji = format_emoji(EMOJIS['USDT'])
    inr_emoji = format_emoji(EMOJIS['INR'])
    star_emoji = format_emoji(EMOJIS['STAR'])
    
    welcome_text = f"""{heading_emoji} <b>Welcome to Crypto Converter Bot</b>

I can convert between:
{ton_emoji} TON
{usdt_emoji} USDT
{inr_emoji} INR
{star_emoji} Telegram Stars

<b>Examples:</b>
• 1ton or 1t
• 10usdt or 10u
• 500inr or 500i
• 100star or 100s

<b>Try it now!</b>"""
    
    bot.send_message(
        message.chat.id,
        welcome_text
    )

@bot.message_handler(commands=['admin'])
def handle_admin(message):
    if not admin_panel.is_admin(message.from_user.id):
        return
    
    asyncio.run(admin_panel.handle_admin_command(message))

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    if message.text is None or message.text.strip() == '':
        return
    
    # Check if user is banned
    if db.is_user_banned(message.from_user.id):
        return
    
    # Check if admin is in broadcast mode
    if message.from_user.id == ADMIN_ID:
        if message.from_user.id in admin_panel.broadcast_data:
            admin_panel.handle_broadcast_message(message)
            return
        if message.from_user.id in admin_panel.awaiting_star_rate:
            admin_panel.handle_new_star_rate(message)
            return
    
    # Register user if not exists
    user = message.from_user
    db.get_or_create_user(
        user.id,
        user.username,
        user.first_name,
        user.last_name
    )
    
    # Process conversion
    asyncio.run(process_conversion(message))

async def process_conversion(message):
    async with process_lock:
        try:
            result = await converter.convert(message.text, message.from_user.id)
            
            if result is None:
                return
            
            # Format response
            ton_emoji = format_emoji(EMOJIS['TON'])
            usdt_emoji = format_emoji(EMOJIS['USDT'])
            inr_emoji = format_emoji(EMOJIS['INR'])
            star_emoji = format_emoji(EMOJIS['STAR'])
            
            response = f"""{ton_emoji} TON : {result['ton']:.4f}
{usdt_emoji} USDT : {result['usdt']:.4f}
{inr_emoji} INR : {result['inr']:.2f}
{star_emoji} STAR : {result['star']:.2f}

𝑫𝒆𝒗𝒆𝒍𝒐𝒑𝒆𝒓 : {DEVELOPER}"""
            
            bot.reply_to(message, response)
            
        except Exception as e:
            logger.error(f"Error processing conversion: {e}")

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    if call.data == 'admin_panel':
        keyboard = admin_panel.get_admin_keyboard()
        heading_emoji = format_emoji(EMOJIS['HEADING'])
        bot.edit_message_text(
            f"{heading_emoji} <b>Admin Panel</b>\n\nSelect an option:",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=keyboard,
            parse_mode='HTML'
        )
        bot.answer_callback_query(call.id)
        return
    
    if call.data.startswith('admin_'):
        asyncio.run(admin_panel.handle_callback(call))
        return
    
    if call.data in ['broadcast_confirm', 'broadcast_cancel', 'star_confirm', 'star_cancel']:
        asyncio.run(admin_panel.handle_callback(call))
        return
    
    if call.data.startswith('ban_') or call.data.startswith('unban_'):
        asyncio.run(admin_panel.handle_callback(call))
        return
    
    bot.answer_callback_query(call.id)

if __name__ == '__main__':
    logger.info("Bot started successfully!")
    try:
        bot.infinity_polling(timeout=30, long_polling_timeout=30)
    except Exception as e:
        logger.error(f"Bot crashed: {e}")
        sys.exit(1)

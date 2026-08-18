import telebot
from telebot import types
import asyncio
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class AdminPanel:
    def __init__(self, bot, db):
        self.bot = bot
        self.db = db
        self.broadcast_data = {}
        self.awaiting_star_rate = {}

    def format_emoji(self, emoji_id, text=""):
        return f'<tg-emoji emoji-id="{emoji_id}">{text}</tg-emoji>'

    def is_admin(self, user_id):
        from config import ADMIN_ID
        return user_id == ADMIN_ID

    def get_admin_keyboard(self):
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        
        buttons = [
            ('👥 Total Users', 'admin_total_users'),
            ('🟢 Active Users', 'admin_active_users'),
            ('📊 User Statistics', 'admin_user_stats'),
            ('📢 Broadcast', 'admin_broadcast'),
            ('🔎 User Information', 'admin_user_info'),
            ('🚫 Ban / Unban', 'admin_ban_unban'),
            ('⚙️ Star Rate Change', 'admin_star_rate'),
            ('📈 API Status', 'admin_api_status')
        ]
        
        for text, callback in buttons:
            keyboard.add(types.InlineKeyboardButton(text, callback_data=callback))
        
        return keyboard

    async def handle_admin_command(self, message):
        if not self.is_admin(message.from_user.id):
            return
        
        keyboard = self.get_admin_keyboard()
        heading_emoji = self.format_emoji('5893365462837760511')
        self.bot.send_message(
            message.chat.id,
            f"{heading_emoji} <b>Admin Panel</b>\n\nSelect an option:",
            reply_markup=keyboard,
            parse_mode='HTML'
        )

    async def handle_callback(self, call):
        if not self.is_admin(call.from_user.id):
            self.bot.answer_callback_query(call.id, "Unauthorized access", show_alert=True)
            return

        if call.data == 'admin_total_users':
            await self.show_total_users(call)
        elif call.data == 'admin_active_users':
            await self.show_active_users(call)
        elif call.data == 'admin_user_stats':
            await self.show_user_stats(call)
        elif call.data == 'admin_broadcast':
            await self.start_broadcast(call)
        elif call.data == 'admin_user_info':
            await self.ask_user_info(call)
        elif call.data == 'admin_ban_unban':
            await self.show_ban_unban_menu(call)
        elif call.data == 'admin_star_rate':
            await self.show_star_rate(call)
        elif call.data == 'admin_api_status':
            await self.show_api_status(call)
        elif call.data.startswith('ban_'):
            user_id = int(call.data.split('_')[1])
            await self.ban_user(call, user_id)
        elif call.data.startswith('unban_'):
            user_id = int(call.data.split('_')[1])
            await self.unban_user(call, user_id)
        elif call.data == 'broadcast_confirm':
            await self.confirm_broadcast(call)
        elif call.data == 'broadcast_cancel':
            await self.cancel_broadcast(call)
        elif call.data == 'star_confirm':
            await self.confirm_star_rate(call)
        elif call.data == 'star_cancel':
            await self.cancel_star_rate(call)

        self.bot.answer_callback_query(call.id)

    async def show_total_users(self, call):
        total = self.db.get_total_users()
        emoji = self.format_emoji('5902335789798265487')
        self.bot.edit_message_text(
            f"{emoji} <b>Total Users</b>\n\nTotal: {total:,}",
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=self.get_back_keyboard()
        )

    async def show_active_users(self, call):
        today = self.db.get_active_users_today()
        week = self.db.get_active_users_week()
        month = self.db.get_active_users_month()
        
        emoji = self.format_emoji('5893168654551355607')
        text = f"{emoji} <b>Active Users</b>\n\n"
        text += f"📅 Today: {today}\n"
        text += f"📊 Last 7 days: {week}\n"
        text += f"📈 Last 30 days: {month}"
        
        self.bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=self.get_back_keyboard()
        )

    async def show_user_stats(self, call):
        total = self.db.get_total_users()
        today = self.db.get_active_users_today()
        week = self.db.get_active_users_week()
        month = self.db.get_active_users_month()
        conversions = self.db.get_total_conversions()
        banned = self.db.get_banned_users_count()
        
        emoji = self.format_emoji('5895444149699612825')
        text = f"{emoji} <b>User Statistics</b>\n\n"
        text += f"👥 Total Users: {total:,}\n"
        text += f"🟢 Active Today: {today}\n"
        text += f"📊 Active This Week: {week}\n"
        text += f"📈 Active This Month: {month}\n"
        text += f"🔄 Total Conversions: {conversions:,}\n"
        text += f"🚫 Banned Users: {banned}"
        
        self.bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=self.get_back_keyboard()
        )

    async def start_broadcast(self, call):
        self.broadcast_data[call.from_user.id] = {}
        self.bot.edit_message_text(
            "📢 <b>Broadcast Message</b>\n\nSend me the message you want to broadcast to all users.\n\nYou can send text, photos, videos, or documents.",
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=self.get_cancel_keyboard()
        )
        self.bot.register_next_step_handler(call.message, self.handle_broadcast_message)

    def handle_broadcast_message(self, message):
        if not self.is_admin(message.from_user.id):
            return
        
        self.broadcast_data[message.from_user.id]['message'] = message
        
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(
            types.InlineKeyboardButton("✅ Send", callback_data='broadcast_confirm'),
            types.InlineKeyboardButton("❌ Cancel", callback_data='broadcast_cancel')
        )
        
        self.bot.send_message(
            message.chat.id,
            "Ready to send this message to all users?",
            reply_markup=keyboard
        )

    async def confirm_broadcast(self, call):
        user_id = call.from_user.id
        if user_id not in self.broadcast_data or 'message' not in self.broadcast_data[user_id]:
            self.bot.send_message(call.message.chat.id, "No message to broadcast. Please start again.")
            return

        msg = self.broadcast_data[user_id]['message']
        users = self.db.get_all_users()
        
        success = 0
        failed = 0
        
        for user in users:
            try:
                if msg.content_type == 'text':
                    self.bot.send_message(user, msg.text)
                elif msg.content_type == 'photo':
                    self.bot.send_photo(user, msg.photo[-1].file_id, caption=msg.caption)
                elif msg.content_type == 'video':
                    self.bot.send_video(user, msg.video.file_id, caption=msg.caption)
                elif msg.content_type == 'document':
                    self.bot.send_document(user, msg.document.file_id, caption=msg.caption)
                success += 1
            except Exception as e:
                failed += 1
                logger.error(f"Failed to send broadcast to {user}: {e}")

        self.bot.edit_message_text(
            f"📢 <b>Broadcast Complete</b>\n\n"
            f"✅ Sent: {success}\n"
            f"❌ Failed: {failed}\n"
            f"👥 Total Users: {len(users)}",
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=self.get_back_keyboard()
        )
        
        del self.broadcast_data[user_id]

    async def cancel_broadcast(self, call):
        user_id = call.from_user.id
        if user_id in self.broadcast_data:
            del self.broadcast_data[user_id]
        
        self.bot.edit_message_text(
            "Broadcast cancelled.",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=self.get_back_keyboard()
        )

    async def ask_user_info(self, call):
        self.bot.edit_message_text(
            "🔎 <b>User Information</b>\n\nSend me the user ID or username to get information.\n\nExample: @username or 123456789",
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=self.get_back_keyboard()
        )
        self.bot.register_next_step_handler(call.message, self.handle_user_info)

    def handle_user_info(self, message):
        if not self.is_admin(message.from_user.id):
            return
        
        query = message.text.strip()
        
        if query.startswith('@'):
            # Search by username
            conn = self.db.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                SELECT user_id, username, first_name, last_name, join_date, last_active, 
                       total_conversions, is_banned
                FROM users WHERE username = ?
            ''', (query[1:],))
            user = cursor.fetchone()
            conn.close()
        else:
            # Search by user ID
            try:
                user_id = int(query)
                user = self.db.get_user_info(user_id)
            except:
                user = None

        if not user:
            self.bot.send_message(
                message.chat.id,
                "User not found. Please check the ID/username and try again.",
                reply_markup=self.get_back_keyboard()
            )
            return

        emoji = self.format_emoji('5893382531037794941')
        text = f"{emoji} <b>User Information</b>\n\n"
        text += f"🆔 User ID: {user[0]}\n"
        text += f"👤 Username: @{user[1] if user[1] else 'N/A'}\n"
        text += f"📝 First Name: {user[2] if user[2] else 'N/A'}\n"
        text += f"📝 Last Name: {user[3] if user[3] else 'N/A'}\n"
        text += f"📅 Joined: {user[4]}\n"
        text += f"🟢 Last Active: {user[5]}\n"
        text += f"🔄 Conversions: {user[6]}\n"
        text += f"🚫 Banned: {'✅ Yes' if user[7] else '❌ No'}"

        self.bot.send_message(
            message.chat.id,
            text,
            parse_mode='HTML',
            reply_markup=self.get_back_keyboard()
        )

    async def show_ban_unban_menu(self, call):
        keyboard = types.InlineKeyboardMarkup(row_width=1)
        keyboard.add(
            types.InlineKeyboardButton("🚫 Ban User", callback_data='ban_menu'),
            types.InlineKeyboardButton("✅ Unban User", callback_data='unban_menu'),
            types.InlineKeyboardButton("🔙 Back", callback_data='admin_panel')
        )
        
        self.bot.edit_message_text(
            "🚫 <b>Ban / Unban User</b>\n\nSelect an option:",
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=keyboard
        )

    async def show_star_rate(self, call):
        current_rate = self.db.get_star_rate()
        emoji = self.format_emoji('5893365724830765382')
        
        self.bot.edit_message_text(
            f"{emoji} <b>Star Rate Settings</b>\n\nCurrent Rate: 1 Star = ₹{current_rate:.2f}\n\nSend the new rate (e.g., 1.50):",
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=self.get_cancel_keyboard()
        )
        self.bot.register_next_step_handler(call.message, self.handle_new_star_rate)

    def handle_new_star_rate(self, message):
        if not self.is_admin(message.from_user.id):
            return
        
        try:
            rate = float(message.text.strip())
            if rate <= 0:
                raise ValueError
            
            self.awaiting_star_rate[message.from_user.id] = rate
            
            keyboard = types.InlineKeyboardMarkup()
            keyboard.add(
                types.InlineKeyboardButton("✅ Confirm", callback_data='star_confirm'),
                types.InlineKeyboardButton("❌ Cancel", callback_data='star_cancel')
            )
            
            self.bot.send_message(
                message.chat.id,
                f"New Star Rate: 1 Star = ₹{rate:.2f}\n\nConfirm?",
                reply_markup=keyboard
            )
        except:
            self.bot.send_message(
                message.chat.id,
                "Invalid rate. Please send a valid number (e.g., 1.50).",
                reply_markup=self.get_back_keyboard()
            )

    async def confirm_star_rate(self, call):
        user_id = call.from_user.id
        if user_id not in self.awaiting_star_rate:
            self.bot.send_message(call.message.chat.id, "No rate to confirm.")
            return
        
        rate = self.awaiting_star_rate[user_id]
        self.db.set_star_rate(rate)
        
        emoji = self.format_emoji('5893365724830765382')
        self.bot.edit_message_text(
            f"{emoji} <b>Star Rate Updated</b>\n\nNew Rate: 1 Star = ₹{rate:.2f}\n\n✅ Successfully updated!",
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=self.get_back_keyboard()
        )
        
        del self.awaiting_star_rate[user_id]

    async def cancel_star_rate(self, call):
        user_id = call.from_user.id
        if user_id in self.awaiting_star_rate:
            del self.awaiting_star_rate[user_id]
        
        self.bot.edit_message_text(
            "Star rate change cancelled.",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=self.get_back_keyboard()
        )

    async def show_api_status(self, call):
        # Get current prices
        from converter import Converter
        converter = Converter(self.db)
        ton_price, usd_to_inr = await converter.fetch_prices()
        
        star_rate = self.db.get_star_rate()
        
        emoji = self.format_emoji('5893365462837760511')
        text = f"{emoji} <b>API & System Status</b>\n\n"
        
        # CoinGecko status
        if ton_price > 0:
            text += f"✅ CoinGecko API: Online\n"
            text += f"   💎 TON Price: ${ton_price:.4f}\n"
        else:
            text += f"❌ CoinGecko API: Offline\n"
        
        # ExchangeRate status
        if usd_to_inr > 0:
            text += f"✅ ExchangeRate API: Online\n"
            text += f"   🇮🇳 USD/INR: ₹{usd_to_inr:.2f}\n"
        else:
            text += f"❌ ExchangeRate API: Offline\n"
        
        text += f"\n⭐ Star Rate: ₹{star_rate:.2f}\n"
        text += f"🔄 Cache Duration: 60 seconds\n"
        text += f"📅 Last Update: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        
        self.bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=self.get_back_keyboard()
        )

    def get_back_keyboard(self):
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(types.InlineKeyboardButton("🔙 Back to Admin Panel", callback_data='admin_panel'))
        return keyboard

    def get_cancel_keyboard(self):
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(types.InlineKeyboardButton("❌ Cancel", callback_data='admin_panel'))
        return keyboard

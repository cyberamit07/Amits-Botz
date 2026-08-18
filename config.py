import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID'))

# API Endpoints
COINGECKO_URL = "https://api.coingecko.com/api/v3/simple/price"
EXCHANGERATE_URL = "https://api.exchangerate-api.com/v4/latest/USD"

# Cache duration in seconds
CACHE_DURATION = 60

# Custom Emoji IDs
EMOJIS = {
    'TON': '5312089704303190455',
    'USDT': '5314431908883488060',
    'INR': '6152069549442208798',
    'STAR': '6120836865093279678',
    'HEADING': '5893365462837760511',
    'TOTAL_USERS': '5902335789798265487',
    'ACTIVE_USERS': '5893168654551355607',
    'USER_STATS': '5895444149699612825',
    'BROADCAST': '5893297890117292323',
    'USER_INFO': '5893382531037794941',
    'BAN': '5893081007153746175',
    'STAR_RATE': '5893365724830765382',
    'API_STATUS': '5893365462837760511'
}

# Developer info
DEVELOPER = "@cyber_amit"

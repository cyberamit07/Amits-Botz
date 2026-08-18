import re
import aiohttp
import asyncio
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class PriceCache:
    def __init__(self):
        self.ton_price = None
        self.usd_to_inr = None
        self.last_update = None
        self.cache_duration = 60  # seconds

    def is_valid(self):
        if self.last_update is None:
            return False
        return (datetime.now() - self.last_update).seconds < self.cache_duration

class Converter:
    def __init__(self, db):
        self.db = db
        self.cache = PriceCache()
        self._lock = asyncio.Lock()

    async def fetch_prices(self):
        async with self._lock:
            if self.cache.is_valid():
                return self.cache.ton_price, self.cache.usd_to_inr

            try:
                async with aiohttp.ClientSession() as session:
                    # Fetch TON price
                    ton_params = {
                        'ids': 'the-open-network,tether',
                        'vs_currencies': 'usd'
                    }
                    async with session.get('https://api.coingecko.com/api/v3/simple/price', 
                                         params=ton_params, timeout=10) as response:
                        if response.status == 200:
                            data = await response.json()
                            ton_price = data.get('the-open-network', {}).get('usd', 0)
                        else:
                            ton_price = self.cache.ton_price or 0

                    # Fetch USD to INR
                    async with session.get('https://api.exchangerate-api.com/v4/latest/USD', 
                                         timeout=10) as response:
                        if response.status == 200:
                            data = await response.json()
                            usd_to_inr = data.get('rates', {}).get('INR', 0)
                        else:
                            usd_to_inr = self.cache.usd_to_inr or 0

                    if ton_price > 0 and usd_to_inr > 0:
                        self.cache.ton_price = ton_price
                        self.cache.usd_to_inr = usd_to_inr
                        self.cache.last_update = datetime.now()
                        return ton_price, usd_to_inr

                return self.cache.ton_price or 0, self.cache.usd_to_inr or 0

            except Exception as e:
                logger.error(f"Error fetching prices: {e}")
                return self.cache.ton_price or 0, self.cache.usd_to_inr or 0

    async def convert(self, text, user_id):
        text = text.lower().strip()
        
        # Patterns for different currencies
        patterns = {
            'ton': [
                r'^(\d+(?:\.\d+)?)\s*(?:ton|t)$',
                r'^(\d+(?:\.\d+)?)\s*(?:ton|t)\s*$'
            ],
            'usdt': [
                r'^(\d+(?:\.\d+)?)\s*(?:usdt|u)$',
                r'^(\d+(?:\.\d+)?)\s*(?:usdt|u)\s*$'
            ],
            'inr': [
                r'^(\d+(?:\.\d+)?)\s*(?:inr|i)$',
                r'^(\d+(?:\.\d+)?)\s*(?:inr|i)\s*$',
                r'^[₹]\s*(\d+(?:\.\d+)?)$',
                r'^₹?(\d+(?:\.\d+)?)₹$',
                r'^(\d+(?:\.\d+)?)\s*₹$'
            ],
            'star': [
                r'^(\d+(?:\.\d+)?)\s*(?:stars?|s)$',
                r'^(\d+(?:\.\d+)?)\s*(?:stars?|s)\s*$',
                r'^(\d+(?:\.\d+)?)\s*[⭐]$',
                r'^[⭐]\s*(\d+(?:\.\d+)?)$'
            ]
        }

        amount = None
        currency = None

        for cur, pats in patterns.items():
            for pat in pats:
                match = re.match(pat, text)
                if match:
                    amount = float(match.group(1))
                    currency = cur
                    break
            if currency:
                break

        if not currency or amount <= 0:
            return None

        # Check if user is banned
        if self.db.is_user_banned(user_id):
            return None

        # Get prices
        ton_price, usd_to_inr = await self.fetch_prices()
        star_rate = self.db.get_star_rate()

        if ton_price == 0 or usd_to_inr == 0:
            return None

        # USDT price is always $1
        usdt_price = 1.0

        # Perform conversion
        results = {}

        if currency == 'ton':
            # Convert TON to USDT, INR, Stars
            usdt_amount = amount * ton_price
            inr_amount = usdt_amount * usd_to_inr
            star_amount = inr_amount / star_rate
            
            results['ton'] = amount
            results['usdt'] = usdt_amount
            results['inr'] = inr_amount
            results['star'] = star_amount

        elif currency == 'usdt':
            # Convert USDT to TON, INR, Stars
            ton_amount = amount / ton_price
            inr_amount = amount * usd_to_inr
            star_amount = inr_amount / star_rate
            
            results['ton'] = ton_amount
            results['usdt'] = amount
            results['inr'] = inr_amount
            results['star'] = star_amount

        elif currency == 'inr':
            # Convert INR to TON, USDT, Stars
            usdt_amount = amount / usd_to_inr
            ton_amount = usdt_amount / ton_price
            star_amount = amount / star_rate
            
            results['ton'] = ton_amount
            results['usdt'] = usdt_amount
            results['inr'] = amount
            results['star'] = star_amount

        elif currency == 'star':
            # Convert Stars to TON, USDT, INR
            inr_amount = amount * star_rate
            usdt_amount = inr_amount / usd_to_inr
            ton_amount = usdt_amount / ton_price
            
            results['ton'] = ton_amount
            results['usdt'] = usdt_amount
            results['inr'] = inr_amount
            results['star'] = amount

        # Update conversion count
        self.db.update_conversion_count(user_id)

        return results

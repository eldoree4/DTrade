# simple telegram wrapper using python-telegram-bot
from telegram import Bot
from typing import Optional

class TelegramBot:
    def __init__(self, token: str, chat_id: Optional[str]):
        self.chat_id = chat_id
        try:
            self.bot = Bot(token=token)
        except Exception:
            self.bot = None

    def send_message(self, text: str):
        if not self.bot or not self.chat_id:
            return False
        try:
            self.bot.send_message(chat_id=self.chat_id, text=text)
            return True
        except Exception:
            return False

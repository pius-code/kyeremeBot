from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes # noqa
from dotenv import load_dotenv
import os
from handler.document_handler import handle_document

from agent.kyerme import agent

load_dotenv()

TOKEN = os.getenv("KYEREME_BOT_KEY") or os.getenv("TELEGRAM_TOKEN")


class TelegramMessageWrapper:
    def __init__(self, update: Update, override_text: str | None = None):
        self.update = update
        if override_text is not None:
            self.text = override_text
        else:
            self.text = update.message.text if update.message and update.message.text else "" # noqa
        self.channel = "telegram"

    async def reply(self, text: str):
        if self.update.message:
            await self.update.message.reply_text(text)

    async def send_typing(self):
        if self.update.effective_chat:
            await self.update.effective_chat.send_action(ChatAction.TYPING)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return
    await update.message.reply_text("Nudge is online.")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    user = update.effective_user
    username = user.username if (user and user.username) else str(user.id if user else "unknown") # noqa

    wrapper = TelegramMessageWrapper(update)
    response = await agent(wrapper, username)
    if response:
        await update.message.reply_text(response)


if not TOKEN:
    raise ValueError("No bot token found in environment variables (KYEREME_BOT_KEY / TELEGRAM_TOKEN)!") # noqa

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)) # noqa
app.add_handler(MessageHandler(filters.Document.ALL, handle_document))

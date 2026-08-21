import os
import tempfile
from pypdf import PdfReader
from telegram import Update
from telegram.ext import ContextTypes
from agent.kyerme import agent
from core.Telegram import TelegramMessageWrapper


def extract_pdf_text(filepath: str) -> str:
    try:
        reader = PdfReader(filepath)
        text_parts = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            if page_text.strip():
                text_parts.append(f"--- Page {i + 1} ---\n{page_text.strip()}")
        return "\n\n".join(text_parts) if text_parts else "[PDF has no extractable text or is an image scan]" # noqa
    except Exception as e:
        return f"[Error extracting PDF text: {e}]"


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.document:
        return

    doc = update.message.document
    filename = doc.file_name or "document.pdf"
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

    if ext != "pdf":
        await update.message.reply_text("For now I can only read PDFs, sorry.")
        return

    file = await context.bot.get_file(doc.file_id)
    local_path = os.path.join(tempfile.gettempdir(), filename)

    try:
        await file.download_to_drive(local_path)
        pdf_text = extract_pdf_text(local_path)
    finally:
        pass

    caption = update.message.caption.strip() if (update.message and update.message.caption) else "" # noqa
    if caption:
        full_text = f"{caption}\n\n[Attached PDF: {filename}]\n{pdf_text}"
    else:
        full_text = f"[Attached PDF: {filename}]\n{pdf_text}"

    user = update.effective_user
    identity_key = user.username if (user and user.username) else str(user.id if user else "unknown") # noqa

    wrapper = TelegramMessageWrapper(update, override_text=full_text)
    response = await agent(wrapper, identity_key)
    if response:
        await update.message.reply_text(response)

    if os.path.exists(local_path):
        try:
            os.remove(local_path)
        except OSError:
            pass

"""
Telegram-бот на основі Telegram Bot API (бібліотека python-telegram-bot v21).

Побудований за прикладом TutorialBot.py
(https://gitlab.com/Athamaxy/telegram-bot-tutorial/-/blob/main/TutorialBot.py).

Підтримувані команди:
    /start   – привітання та список команд
    /help    – список команд
    /menu    – інлайн-меню з двома сторінками (кнопки Next / Back / Tutorial)
    /scream  – увімкнути режим "крику": бот повторює повідомлення ВЕЛИКИМИ ЛІТЕРАМИ
    /whisper – вимкнути режим "крику": бот повторює повідомлення як є

Будь-яке інше повідомлення бот повертає назад (echo) з урахуванням режиму.
"""

import logging
import os

from telegram import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
# httpx логує кожен запит до API – приглушуємо, щоб не засмічувати консоль
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Тексти та розмітка меню
# ---------------------------------------------------------------------------
FIRST_MENU = "<b>Меню 1</b>\n\nГарне меню з блискучою інлайн-кнопкою."
SECOND_MENU = "<b>Меню 2</b>\n\nЩе краще меню з ще більшою кількістю блискучих кнопок."

NEXT_BUTTON = "Next"
BACK_BUTTON = "Back"
TUTORIAL_BUTTON = "Tutorial"

FIRST_MENU_MARKUP = InlineKeyboardMarkup(
    [[InlineKeyboardButton(NEXT_BUTTON, callback_data=NEXT_BUTTON)]]
)
SECOND_MENU_MARKUP = InlineKeyboardMarkup(
    [
        [InlineKeyboardButton(BACK_BUTTON, callback_data=BACK_BUTTON)],
        [InlineKeyboardButton(TUTORIAL_BUTTON, url="https://core.telegram.org/bots/api")],
    ]
)

HELP_TEXT = (
    "Доступні команди:\n"
    "/menu – показати інлайн-меню\n"
    "/scream – я повторюватиму твої повідомлення ВЕЛИКИМИ ЛІТЕРАМИ\n"
    "/whisper – я повторюватиму повідомлення як є\n"
    "/help – ця довідка\n\n"
    "Надішли будь-яке повідомлення – і я його повторю."
)

SCREAMING_KEY = "screaming"


# ---------------------------------------------------------------------------
# Обробники команд
# ---------------------------------------------------------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    await update.message.reply_text(f"Привіт, {user.first_name}! 👋\n\n{HELP_TEXT}")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT)


async def scream(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Вмикає режим крику для поточного чату."""
    context.chat_data[SCREAMING_KEY] = True
    await update.message.reply_text("ТЕПЕР Я КРИЧУ! 📢")


async def whisper(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Вимикає режим крику для поточного чату."""
    context.chat_data[SCREAMING_KEY] = False
    await update.message.reply_text("тепер я шепочу... 🤫")


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Надсилає перше меню з інлайн-кнопкою Next."""
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=FIRST_MENU,
        parse_mode=ParseMode.HTML,
        reply_markup=FIRST_MENU_MARKUP,
    )


async def button_tap(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обробляє натискання інлайн-кнопок меню: перемикає сторінки."""
    query = update.callback_query
    data = query.data

    if data == NEXT_BUTTON:
        text, markup = SECOND_MENU, SECOND_MENU_MARKUP
    elif data == BACK_BUTTON:
        text, markup = FIRST_MENU, FIRST_MENU_MARKUP
    else:
        await query.answer()
        return

    # Прибираємо "годинник завантаження" на кнопці
    await query.answer()
    # Редагуємо те саме повідомлення замість надсилання нового
    await query.edit_message_text(text=text, parse_mode=ParseMode.HTML, reply_markup=markup)


async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Повторює повідомлення користувача з урахуванням режиму крику."""
    message = update.message
    screaming = context.chat_data.get(SCREAMING_KEY, False)

    if screaming and message.text:
        # upper() не змінює довжину тексту для більшості символів,
        # тож форматування (entities) залишається коректним
        await context.bot.send_message(
            chat_id=message.chat_id,
            text=message.text.upper(),
            entities=message.entities,
        )
    else:
        # copy() пересилає будь-який тип повідомлення (текст, фото, стікер...)
        await message.copy(chat_id=message.chat_id)


async def post_init(application: Application) -> None:
    """Реєструє список команд, щоб вони з'явилися в меню Telegram-клієнта."""
    await application.bot.set_my_commands(
        [
            BotCommand("menu", "Показати інлайн-меню"),
            BotCommand("scream", "Повторювати ВЕЛИКИМИ ЛІТЕРАМИ"),
            BotCommand("whisper", "Повторювати як є"),
            BotCommand("help", "Довідка"),
        ]
    )


def main() -> None:
    # Підтягуємо змінні з .env, якщо встановлено python-dotenv
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass

    token = os.getenv("BOT_TOKEN")
    if not token:
        raise SystemExit(
            "Не задано BOT_TOKEN. Створіть файл .env (див. .env.example) "
            "або задайте змінну оточення BOT_TOKEN."
        )

    application = Application.builder().token(token).post_init(post_init).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("scream", scream))
    application.add_handler(CommandHandler("whisper", whisper))
    application.add_handler(CommandHandler("menu", menu))
    application.add_handler(CallbackQueryHandler(button_tap))
    # Усі повідомлення, що не є командами
    application.add_handler(MessageHandler(~filters.COMMAND, echo))

    logger.info("Бот запущено. Натисніть Ctrl+C для зупинки.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()

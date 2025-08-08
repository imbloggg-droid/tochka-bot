import os
from dotenv import load_dotenv
from openai import OpenAI
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters, ConversationHandler

# Загрузка переменных окружения из .env
load_dotenv()
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]

client = OpenAI(
    api_key=os.environ["OPENROUTER_API_KEY"],
    base_url="https://openrouter.ai/api/v1"
)

CHOOSE_PLATFORM, ENTER_TOPIC = range(2)

platform_keyboard = [
    ["Telegram", "Instagram"],
    ["Threads/Twitter", "VK/OK"]
]
reply_markup = ReplyKeyboardMarkup(platform_keyboard, one_time_keyboard=True, resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я пишу посты для соцсетей. Выбери платформу:",
        reply_markup=reply_markup
    )
    return CHOOSE_PLATFORM

async def choose_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    platform = update.message.text
    context.user_data['platform'] = platform
    await update.message.reply_text(
        f"Напиши тему поста для {platform}:",
        reply_markup=ReplyKeyboardRemove()
    )
    return ENTER_TOPIC

async def generate_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    topic = update.message.text
    platform = context.user_data.get('platform', 'социальные сети')

    prompt = f"""
Ты профессиональный копирайтер. Напиши короткий пост по теме: "{topic}" для платформы {platform}.
Telegram: деловой, дружелюбный стиль, без эмодзи, можно длиннее.
Instagram: эмоциональный стиль, можно эмодзи, коротко.
Twitter: кратко, до 280 символов, допускается ирония.
VK/OK: нейтральный стиль, 1–2 абзаца, дружелюбно.

Добавь заголовок (если уместно), текст и завершение с вопросом или вовлечением.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты копирайтер, создающий тексты для соцсетей."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=600
        )
        result = response.choices[0].message.content
        await update.message.reply_text(result)

    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка генерации: {str(e)}")

    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Действие отменено.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

def main():
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            CHOOSE_PLATFORM: [MessageHandler(filters.TEXT & ~filters.COMMAND, choose_platform)],
            ENTER_TOPIC: [MessageHandler(filters.TEXT & ~filters.COMMAND, generate_post)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv_handler)
    print("✅ Бот запущен.")
    app.run_polling()

if __name__ == "__main__":
    main()

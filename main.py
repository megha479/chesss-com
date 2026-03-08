import os
from dotenv import load_dotenv
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from handlers.commands import (
    start, cdc_challenge, stats, test_puzzle, 
    handle_text_commands, handle_puzzle_answer, get_chess_news
)
from utils.scheduler import setup_jobs

# Load environment variables from .env
load_dotenv()

def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        print("Error: BOT_TOKEN not found.")
        return

    # Create the Application
    app = Application.builder().token(token).build()

    # 1. Standard Command Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cdc", cdc_challenge))
    app.add_handler(CommandHandler("challenge", cdc_challenge))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("news", get_chess_news))
    app.add_handler(CommandHandler("testpuzzle", test_puzzle))

    # 2. Callback Query Handler (Handles clicks on Correct/Wrong buttons)
    app.add_handler(CallbackQueryHandler(handle_puzzle_answer))

    # 3. Message Handler (Handles "cdc 1+0" without the slash)
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_text_commands))

    # Setup Morning/Evening News via the scheduler
    setup_jobs(app)

    print("Bot is running... 🚀")
    app.run_polling()

if __name__ == "__main__":
    main()
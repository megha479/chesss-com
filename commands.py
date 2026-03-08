import requests
import feedparser
from telegram import Update
from telegram.ext import ContextTypes
from constants import CHALLENGE_URLS, START_MSG, HEADERS

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sends the welcome message."""
    await update.message.reply_text(START_MSG)

async def cdc_challenge(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Supports dynamic formats like 1+0, 0.25+0, 0.5+0.
    Calculates seconds automatically for the Chess.com URL.
    """
    if not context.args:
        await update.message.reply_text("Usage: cdc 1+0 or cdc 0.5+0")
        return

    raw_format = context.args[0]
    try:
        if raw_format in CHALLENGE_URLS:
            url = CHALLENGE_URLS[raw_format]
        else:
            # Dynamically calculate seconds from minutes
            minutes = float(raw_format.split('+')[0])
            seconds = int(minutes * 60)
            url = f"https://www.chess.com/play/online/new?timeControl={seconds}"
        
        await update.message.reply_text(
            f"⚔️ <b>{raw_format} Challenge</b>\nClick to play: {url}", 
            parse_mode="HTML"
        )
    except Exception:
        await update.message.reply_text("Invalid format. Use e.g., cdc 0.5+0")

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Fetches user stats from Chess.com."""
    if not context.args:
        await update.message.reply_text("Usage: /stats username")
        return
        
    username = context.args[0]
    try:
        response = requests.get(f"https://api.chess.com/pub/player/{username}/stats", headers=HEADERS)
        data = response.json()
        bullet = data.get('chess_bullet', {}).get('last', {}).get('rating', 'N/A')
        blitz = data.get('chess_blitz', {}).get('last', {}).get('rating', 'N/A')
        
        await update.message.reply_text(
            f"📊 <b>Stats for {username}</b>\n\n🏎 Bullet: {bullet}\n⚡ Blitz: {blitz}",
            parse_mode="HTML"
        )
    except Exception:
        await update.message.reply_text("❌ User not found.")

async def get_chess_news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Fetches and sends the latest 5 headlines from Chess.com RSS."""
    rss_url = "https://www.chess.com/rss/news"
    try:
        feed = feedparser.parse(rss_url)
        if not feed.entries:
            await update.message.reply_text("📭 No news found at the moment.")
            return

        news_text = "📰 <b>Latest Chess.com News</b>\n\n"
        for entry in feed.entries[:5]:
            news_text += f"🔹 <b>{entry.title}</b>\n🔗 <a href='{entry.link}'>Read More</a>\n\n"
        
        await update.message.reply_text(news_text, parse_mode="HTML")
    except Exception as e:
        await update.message.reply_text(f"❌ Error fetching news: {e}")

async def handle_text_commands(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles 'cdc 1+0' without the forward slash."""
    if not update.message or not update.message.text:
        return
        
    text = update.message.text.lower().split()
    if text and text[0] == "cdc":
        context.args = text[1:]
        await cdc_challenge(update, context)

async def handle_puzzle_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles button clicks with HTML mentions to prevent parsing errors."""
    query = update.callback_query
    await query.answer() 
    
    user = query.from_user
    mention = f'<a href="tg://user?id={user.id}">{user.first_name}</a>'

    if query.data == "correct_answer":
        await query.edit_message_caption(
            caption=f"✅ <b>Correct Move!</b>\n\n🎯 Well played {mention}! You found the solution. 🏆",
            parse_mode="HTML"
        )
    else:
        await query.edit_message_caption(
            caption=f"❌ <b>Incorrect!</b>\n\n{mention} picked the wrong move. Panel closed.",
            parse_mode="HTML"
        )

async def test_puzzle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin command to trigger a puzzle manually."""
    from utils.scheduler import fetch_and_send_puzzle
    class MockJob:
        def __init__(self, chat_id): self.chat_id = chat_id
    context.job = MockJob(update.effective_chat.id)
    await fetch_and_send_puzzle(context)
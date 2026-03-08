import os
import logging
import requests
import random
import io
import chess.pgn  #
from datetime import time, timezone
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, ContextTypes
from constants import HEADERS

# Configure logging to track puzzle delivery and side-to-move context
logging.basicConfig(level=logging.INFO)

async def fetch_and_send_puzzle(context: ContextTypes.DEFAULT_TYPE):
    """
    Fetches a random puzzle, synchronizes the board state, 
    and generates realistic legal options.
    """
    chat_id = context.job.chat_id
    try:
        # 1. Fetch a RANDOM puzzle from Chess.com
        response = requests.get("https://api.chess.com/pub/puzzle/random", headers=HEADERS)
        response.raise_for_status()
        data = response.json()
        
        # 2. Parse the PGN and synchronize the board to the puzzle start
        pgn_text = data.get('pgn', '')
        game = chess.pgn.read_game(io.StringIO(pgn_text))
        board = game.board()
        
        # Puzzles often start after an initial move. We must push all moves 
        # except the last one to reach the position in the image.
        moves = list(game.mainline_moves())
        for move in moves[:-1]:
            board.push(move)
            
        # 3. Identify the legal solution move
        solution_move = moves[-1]
        solution_san = board.san(solution_move) # Correct notation for the button

        # 4. Generate REALISTIC legal moves as decoys
        # Only include moves that are physically possible in this position.
        legal_moves = [board.san(m) for m in board.legal_moves if board.san(m) != solution_san]
        
        # Select up to 2 random legal moves as wrong options
        wrong_choices = random.sample(legal_moves, min(len(legal_moves), 2))

        # 5. Build the interactive keyboard
        # callback_data must match the handler in commands.py.
        options = [InlineKeyboardButton(solution_san, callback_data="correct_answer")]
        for move in wrong_choices:
            options.append(InlineKeyboardButton(move, callback_data="wrong_answer"))
        
        random.shuffle(options) # Mix the solution with the decoys
        reply_markup = InlineKeyboardMarkup([options])

        # 6. Determine side to move and format the caption
        turn = "White" if board.turn == chess.WHITE else "Black"
        rating = data.get('rating', 'Random')
        
        caption = (
            f"🧩 <b>Daily Chess Puzzle</b>\n"
            f"🏅 <b>Rating:</b> {rating}\n"
            f"🏁 <b>Side to Move:</b> {turn}\n\n"
            f"<i>{data.get('title')}</i>\n\n"
            f"Find the best move for {turn}!"
        )

        # 7. Send the puzzle with the board image and options
        await context.bot.send_photo(
            chat_id=chat_id, 
            photo=data.get('image'), 
            caption=caption, 
            reply_markup=reply_markup,
            parse_mode="HTML"
        )
        logging.info(f"Random puzzle sent to {chat_id} (Solution: {solution_san})")
        
    except Exception as e:
        logging.error(f"Puzzle Error: {e}")

def setup_jobs(app: Application):
    """
    Schedules automated puzzles for your group.
    Times: 9:00 AM and 9:00 PM IST (3:30 and 15:30 UTC).
    """
    chat_id = os.getenv("GROUP_CHAT_ID") 
    if not chat_id:
        logging.warning("GROUP_CHAT_ID missing in .env. Scheduler inactive.")
        return

    # Morning Puzzle
    app.job_queue.run_daily(
        fetch_and_send_puzzle, 
        time=time(3, 30, tzinfo=timezone.utc), 
        chat_id=chat_id,
        name="morning_puzzle"
    )

    # Evening Puzzle
    app.job_queue.run_daily(
        fetch_and_send_puzzle, 
        time=time(15, 30, tzinfo=timezone.utc), 
        chat_id=chat_id,
        name="evening_puzzle"
    )
    logging.info("Scheduler initialized successfully with random puzzle support.")
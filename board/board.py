import chess
import logging
from pathlib import Path
import time

log_dir = Path(__file__).resolve().parent.parent / "logs"
log_dir.mkdir(exist_ok=True)

logger = logging.getLogger("board")
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.FileHandler(log_dir / "board.log")
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.propagate = False


class ChessBoard:
    MOVE_TIME_LIMIT = 60

    def __init__(self):
        self.board = chess.Board()
        self.move_counter = 0       
        self.ply_counter = 0        
        logger.info("Board Initialized")

    def push_move(self, move_san: str, move_start_time: float) -> dict:

        if move_san.lower() in {"exit", "quit", "resign"}:
            timed_out_side = "white" if (self.ply_counter + 1) % 2 == 1 else "black"
            self.ply_counter += 1
            logger.info("User wished to exit the game")
            return {
                "status": "user_exit",
                "ply_counter": self.ply_counter,
                "exit_side": timed_out_side,
            }

        elapsed = time.time() - move_start_time
        if elapsed > self.MOVE_TIME_LIMIT:
            timed_out_side = "white" if (self.ply_counter + 1) % 2 == 1 else "black"
            self.ply_counter += 1
            logger.warning("Move time limit exhausted")
            return {
                "status": "timeout",
                "ply_counter": self.ply_counter,
                "timeout_side": timed_out_side,
            }

        if self.board.is_game_over():
            logger.error("Move attempted after game over")
            return {"status": "game_over"}

        logger.info(f"Move received: {move_san}")

        fen_before = self.board.fen()

        try:
            self.board.push_san(move_san)
        except ValueError:
            logger.error(f"Illegal move: {move_san}")
            return {"status": "illegal_move"}

        self.move_counter += 1
        self.ply_counter += 1

        last_move_side = "white" if self.ply_counter % 2 == 1 else "black"

        if self.board.is_checkmate():
            logger.info("Checkmate Detected")

        return {
            "status": "ok",
            "fen_before": fen_before,         
            "fen": self.board.fen(),
            "move_counter": self.move_counter,
            "ply_counter": self.ply_counter,
            "last_move_side": last_move_side,
            "is_checkmate": self.board.is_checkmate(),
            "is_game_over": self.board.is_game_over(),
        }
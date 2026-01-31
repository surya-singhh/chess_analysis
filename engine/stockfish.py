import chess
import chess.engine
import logging
from pathlib import Path

# ================= LOGGER SETUP =================
log_dir = Path(__file__).resolve().parent.parent / "logs"
log_dir.mkdir(exist_ok=True)

logger = logging.getLogger("engine")
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.FileHandler(log_dir / "engine.log")
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.propagate = False
# ===============================================


# ================= CONSTANTS ====================
PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
}

CENTER_SQUARES = [chess.D4, chess.E4, chess.D5, chess.E5]
# ===============================================


class StockfishEngine:
    def __init__(self, engine_path: str = "/opt/homebrew/bin/stockfish", depth: int = 18):
        self.engine_path = engine_path
        self.depth = depth

        logger.info(f"Starting Stockfish at depth {depth}")
        self.engine = chess.engine.SimpleEngine.popen_uci(self.engine_path)

    # -------------------------------------------------
    # BASIC POSITION ANALYSIS
    # -------------------------------------------------
    def analyse_fen(self, fen: str) -> dict:
        board = chess.Board(fen)

        info = self.engine.analyse(
            board,
            chess.engine.Limit(depth=self.depth)
        )

        score = info["score"].pov(board.turn)

        if score.is_mate():
            evaluation = {"type": "mate", "value": score.mate()}
        else:
            evaluation = {"type": "cp", "value": score.score()}

        best_move = info.get("pv", [None])[0]

        logger.info(f"Evaluation: {evaluation}, Best move: {best_move}")

        return {
            "fen": fen,
            "evaluation": evaluation,
            "best_move": best_move.uci() if best_move else None,
            "pv": [m.uci() for m in info.get("pv", [])],
            "depth": self.depth,
        }

    # -------------------------------------------------
    # MOVE CLASSIFICATION (BEST / INACCURACY / MISTAKE / BLUNDER)
    # -------------------------------------------------
    def classify_move(self, fen_before: str, fen_after: str) -> dict:
        board_before = chess.Board(fen_before)

        info_best = self.engine.analyse(
            board_before,
            chess.engine.Limit(depth=self.depth)
        )

        best_move = info_best["pv"][0]

        board_best = board_before.copy()
        board_best.push(best_move)

        best_eval = self._eval_cp(board_best, board_before.turn)
        player_eval = self._eval_cp(chess.Board(fen_after), board_before.turn)

        eval_drop = best_eval - player_eval

        if eval_drop <= 10:
            label = "best"
        elif eval_drop <= 50:
            label = "inaccuracy"
        elif eval_drop <= 150:
            label = "mistake"
        else:
            label = "blunder"

        logger.info(f"Move classified as {label} (drop: {eval_drop} cp)")

        return {
            "classification": label,
            "eval_drop_cp": eval_drop,
            "best_move": best_move.uci(),
            "best_eval_cp": best_eval,
            "player_eval_cp": player_eval,
        }

    # -------------------------------------------------
    # STEP 2 — POSITION COMPARISON FEATURES (FOR LLM)
    # -------------------------------------------------
    def compare_positions(self, fen_before: str, fen_after: str) -> dict:
        board_before = chess.Board(fen_before)

        info_best = self.engine.analyse(
            board_before,
            chess.engine.Limit(depth=self.depth)
        )
        best_move = info_best["pv"][0]

        board_best = board_before.copy()
        board_best.push(best_move)
        board_after = chess.Board(fen_after)

        comparison = {
            "best_move": best_move.uci(),
            "material": {
                "before": self._material_score(board_before),
                "after_player": self._material_score(board_after),
                "after_best": self._material_score(board_best),
            },
            "king_safety": {
                "player_in_check": board_after.is_check(),
                "best_in_check": board_best.is_check(),
                "player_castling_rights": board_after.castling_rights,
                "best_castling_rights": board_best.castling_rights,
            },
            "center_control": {
                "player": self._center_control(board_after, board_before.turn),
                "best": self._center_control(board_best, board_before.turn),
            },
            "tactical": {
                "eval_after_player": self._eval_cp(board_after, board_before.turn),
                "eval_after_best": self._eval_cp(board_best, board_before.turn),
            }
        }

        logger.info("Comparison features extracted")
        return comparison

    # -------------------------------------------------
    # HELPERS
    # -------------------------------------------------
    def _eval_cp(self, board: chess.Board, pov: chess.Color) -> int:
        score = self.engine.analyse(
            board,
            chess.engine.Limit(depth=self.depth)
        )["score"].pov(pov)

        if score.is_mate():
            return 10_000 if score.mate() > 0 else -10_000
        return score.score()

    def _material_score(self, board: chess.Board) -> int:
        score = 0
        for piece, value in PIECE_VALUES.items():
            score += len(board.pieces(piece, chess.WHITE)) * value
            score -= len(board.pieces(piece, chess.BLACK)) * value
        return score

    def _center_control(self, board: chess.Board, color: chess.Color) -> int:
        return sum(len(board.attackers(color, sq)) for sq in CENTER_SQUARES)

    # -------------------------------------------------
    def close(self):
        logger.info("Closing Stockfish engine")
        self.engine.quit()
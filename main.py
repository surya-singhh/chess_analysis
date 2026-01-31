import time

from board.board import ChessBoard
from engine.stockfish import StockfishEngine
from llm.llm_client import LLMClient


def main():
    board = ChessBoard()
    engine = StockfishEngine(depth=18)
    llm = LLMClient()

    print("\n♟️ Chess Analysis Started (type 'exit' to quit)\n")

    while True:
        move_start = time.time()
        move = input("Enter move: ").strip()

        # ---- Board ----
        board_result = board.push_move(move, move_start)

        if board_result["status"] != "ok":
            print(f"\nGame ended: {board_result['status']}")
            break

        fen_before = board_result["fen_before"]
        fen_after = board_result["fen"]

        # ---- Engine ----
        classification = engine.classify_move(
            fen_before=fen_before,
            fen_after=fen_after
        )

        comparison = engine.compare_positions(
            fen_before=fen_before,
            fen_after=fen_after
        )

        # ---- LLM input ----
        llm_input = {
            "side": board_result["last_move_side"],
            "classification": classification["classification"],
            "eval_drop_cp": classification["eval_drop_cp"],

            "material_before": comparison["material"]["before"],
            "material_after_player": comparison["material"]["after_player"],
            "material_after_best": comparison["material"]["after_best"],

            "player_in_check": comparison["king_safety"]["player_in_check"],
            "best_in_check": comparison["king_safety"]["best_in_check"],
            "player_castling_rights": comparison["king_safety"]["player_castling_rights"],
            "best_castling_rights": comparison["king_safety"]["best_castling_rights"],

            "player_center_control": comparison["center_control"]["player"],
            "best_center_control": comparison["center_control"]["best"],

            "eval_after_player": comparison["tactical"]["eval_after_player"],
            "eval_after_best": comparison["tactical"]["eval_after_best"],

            "best_move": comparison["best_move"],
        }

        # ---- Gemini ----
        explanation = llm.explain_move(llm_input)

        print("\n🧠 Engine Verdict")
        print(f"Classification : {classification['classification']}")
        print(f"Eval drop      : {classification['eval_drop_cp']} cp")
        print(f"Best move      : {classification['best_move']}")

        print("\n📖 Explanation")
        print(explanation)
        print("\n" + "-" * 60 + "\n")

        if board_result["is_game_over"]:
            print("🏁 Checkmate. Game over.")
            break

    engine.close()


if __name__ == "__main__":
    main()
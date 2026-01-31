import chess
import chess.engine

#print('chess library imported')

board = chess.Board()

board.push_san("Nf3")
#print(board)

fen = board.fen()
print(fen)

engine = chess.engine.SimpleEngine.popen_uci("/opt/homebrew/bin/stockfish")

info = engine.analyse(board,
        chess.engine.Limit(depth = 18))

score = info["score"].pov(board.turn)
print(score)
engine.quit()
import hexcore

from core.game_engine import GameEngine


class PybindEngine(GameEngine):
    # реалізація абстрактних функцій з game_engine
    # рівень easy це ShortestPathStrategy
    # рівень hard це MctsStrategy

    def __init__(self, think_ms=2000):
        self._detector = hexcore.BfsDetector()
        self._budget = hexcore.TimeBudget(think_ms)
        self._strategies = {
            "easy": hexcore.ShortestPathStrategy(),
            "hard": hexcore.MctsStrategy(self._detector),
        }
        self._game = None

    def _require_game(self):
        if self._game is None:
            raise RuntimeError("Game is not started")
        return self._game

    def _strategy(self, level):
        if level not in self._strategies:
            raise ValueError("Unknown level: " + str(level))
        return self._strategies[level]

    @staticmethod
    def _color(player):
        if player == hexcore.Player.Red:
            return "red"
        return "blue"

    def new_game(self, size):
        # Game сам перевіряє розмір (7-11) і кидає ValueError.
        self._game = hexcore.Game(size, self._detector)

    def play(self, row, col):
        self._require_game().play(hexcore.Position(row, col))

    def swap(self):
        self._require_game().swap()

    def size(self):
        return self._require_game().board().size

    def cell(self, row, col):
        board = self._require_game().board()
        if not board.in_bounds(hexcore.Position(row, col)):
            raise ValueError("Cell is outside the board")
        value = board.at(hexcore.Position(row, col))
        if value == hexcore.Cell.Red:
            return "red"
        if value == hexcore.Cell.Blue:
            return "blue"
        return "empty"

    def current_player(self):
        return self._color(self._require_game().current_player())

    def winner(self):
        winner = self._require_game().winner()
        if winner is None:
            return None
        return self._color(winner)

    def winning_path(self):
        game = self._require_game()
        winner = game.winner()
        if winner is None:
            return []
        path = self._detector.winning_path(game.board(), winner)
        result = []
        for pos in path:
            result.append((pos.row, pos.col))
        return result

    def can_swap(self):
        return self._require_game().can_swap()

    def choose_move(self, level):
        game = self._require_game()
        strategy = self._strategy(level)
        pos = strategy.choose_move(game, self._budget)
        return (pos.row, pos.col)

    def decide_swap(self, level):
        game = self._require_game()
        strategy = self._strategy(level)
        return strategy.decide_swap(game)

    def snapshot(self):
        return self._require_game().create_memento()

    def restore(self, memento):
        self._require_game().restore(memento)
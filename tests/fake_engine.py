from core.game_engine import GameEngine


class FakeGameEngine(GameEngine):
    # ігровий двигун без cpp компоненти
    # перший хід червоного, потім хід синього (з можливістю обміну), далі по черзі
    # перемагає той, хто першим матиме win_count каменів

    #   win_count  скільки каменів потрібно для перемоги
    #   ai_swaps   чи хоче ШІ робити обмін
    #   gate       якщо задано (threading.Event), choose_move чекає на нього
    #   fail       якщо True, choose_move кидає RuntimeError

    def __init__(self):
        self.stones = {}
        self.current = "red"
        self.phase = "none"
        self.winner_color = None
        self.win_count = 4
        self.ai_swaps = False
        self.gate = None
        self.fail = False
        self.board_size = 0

    def new_game(self, size):
        if size < 7 or size > 11:
            raise ValueError("Bad size")
        self.board_size = size
        self.stones = {}
        self.current = "red"
        self.phase = "opening"
        self.winner_color = None

    def _check_started(self):
        if self.phase == "none":
            raise RuntimeError("Game is not started")

    def play(self, row, col):
        self._check_started()
        if self.winner_color is not None:
            raise RuntimeError("The game is over")
        if row < 0 or row >= self.board_size or col < 0 or col >= self.board_size:
            raise ValueError("Outside the board")
        if (row, col) in self.stones:
            raise ValueError("Cell is not empty")

        self.stones[(row, col)] = self.current
        if self.phase == "opening":
            self.phase = "swap"
            self.current = "blue"
        elif self.phase == "swap":
            self.phase = "playing"
            self.current = "red"
        else:
            count = 0
            for color in self.stones.values():
                if color == self.current:
                    count += 1
            if count >= self.win_count:
                self.winner_color = self.current
            elif self.current == "red":
                self.current = "blue"
            else:
                self.current = "red"

    def swap(self):
        self._check_started()
        if self.phase != "swap":
            raise RuntimeError("Swap is not allowed")
        (row, col), = list(self.stones.keys())
        del self.stones[(row, col)]
        self.stones[(col, row)] = "blue"
        self.current = "red"
        self.phase = "playing"

    def size(self):
        self._check_started()
        return self.board_size

    def cell(self, row, col):
        self._check_started()
        if row < 0 or row >= self.board_size or col < 0 or col >= self.board_size:
            raise ValueError("Outside the board")
        return self.stones.get((row, col), "empty")

    def current_player(self):
        self._check_started()
        return self.current

    def winner(self):
        self._check_started()
        return self.winner_color

    def winning_path(self):
        result = []
        if self.winner_color is None:
            return result
        for position in sorted(self.stones.keys()):
            if self.stones[position] == self.winner_color:
                result.append(position)
        return result

    def can_swap(self):
        self._check_started()
        return self.phase == "swap"

    def _check_level(self, level):
        if level != "easy" and level != "hard":
            raise ValueError("Unknown level")

    def choose_move(self, level):
        self._check_started()
        self._check_level(level)
        if self.gate is not None:
            self.gate.wait(5)
        if self.fail:
            raise RuntimeError("boom")
        for row in range(self.board_size):
            for col in range(self.board_size):
                if (row, col) not in self.stones:
                    return (row, col)
        raise RuntimeError("No moves")

    def decide_swap(self, level):
        self._check_started()
        self._check_level(level)
        return self.ai_swaps

    def snapshot(self):
        self._check_started()
        return (dict(self.stones), self.current, self.phase, self.winner_color)

    def restore(self, memento):
        self._check_started()
        self.stones = dict(memento[0])
        self.current = memento[1]
        self.phase = memento[2]
        self.winner_color = memento[3]
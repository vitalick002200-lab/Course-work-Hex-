from typing import Optional


class MoveRecord:
    # один запис ходу kind place (камінь у клітинку row, col) або swap (обмін)
    # це обєкт для перенесення даних у файл, тому поля публічні їх читає ObjectMapper

    kind: str
    row: Optional[int]
    col: Optional[int]

    def __init__(self, kind, row=None, col=None):
        self.kind = kind
        self.row = row
        self.col = col


class SavedGame:
    # збережена партія з параметрами та списоком виконаних ходів по черзі
    # скасовані ходи не зберігаються.

    FORMAT_VERSION = 2

    version: int
    size: int
    mode: str
    level: str
    moves: list[MoveRecord]
    time_limit: Optional[int]
    red_left: Optional[float]
    blue_left: Optional[float]

    def __init__(self, size, mode, level, moves, time_limit=None, red_left=None, blue_left=None):
        self.version = SavedGame.FORMAT_VERSION
        self.size = size
        self.mode = mode
        self.level = level
        self.moves = moves
        
        self.time_limit = time_limit
        self.red_left = red_left
        self.blue_left = blue_left

from commands.command import Command

class PlaceStoneCommand(Command):
    # дія ходу, перед початком робить снепшот (патерн Memento)

    def __init__(self, engine, row, col):
        self._engine = engine
        self._row = row
        self._col = col
        self._before = None

    def execute(self):
        self._before = self._engine.snapshot()
        self._engine.play(self._row, self._col)

    def describe(self):
        return ("place", self._row, self._col)

    def undo(self):
        if self._before is None:
            raise RuntimeError("Command wasnt executed")
        self._engine.restore(self._before)
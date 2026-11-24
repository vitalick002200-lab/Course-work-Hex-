from commands.command import Command

class SwapCommand(Command):
    # клас для обміну, як і з ходом, робить снепшот

    def __init__(self, engine):
        self._engine = engine
        self._before = None

    def execute(self):
        self._before = self._engine.snapshot()
        self._engine.swap()

    def describe(self):
        return ("swap", None, None)

    def undo(self):
        if self._before is None:
            raise RuntimeError("Command wasnt executed")
        self._engine.restore(self._before)
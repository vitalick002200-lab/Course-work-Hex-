class CommandHistory:
    # повтор та скасування у вигляді стеку

    def __init__(self):
        self._undo_stack = []
        self._redo_stack = []

    def run(self, command):
        command.execute()
        self._undo_stack.append(command)
        # після нового ходу повторювати скасовані ходи вже буде пізно
        self._redo_stack.clear()

    def undo(self):
        if not self.can_undo():
            raise RuntimeError("Theres nothing")
        command = self._undo_stack.pop()
        command.undo()
        self._redo_stack.append(command)

    def redo(self):
        if not self.can_redo():
            raise RuntimeError("Theres nothing")
        command = self._redo_stack.pop()
        command.execute()
        self._undo_stack.append(command)

    def can_undo(self):
        return len(self._undo_stack) > 0

    def can_redo(self):
        return len(self._redo_stack) > 0

    def commands(self):
        return list(self._undo_stack)

    def clear(self):
        self._undo_stack.clear()
        self._redo_stack.clear()
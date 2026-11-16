import threading

class AIWorker(threading.Thread):
    # використовування потоків
    # результати буде приймати контррл після кінця поттку

    def __init__(self, engine, level):
        super().__init__(daemon=True)
        self._engine = engine
        self._level = level
        self._swap = False
        self._move = None
        self._error = None
        self._finished = threading.Event()

    def run(self):
        try:
            if self._engine.can_swap() and self._engine.decide_swap(self._level):
                self._swap = True
            else:
                self._move = self._engine.choose_move(self._level)
        except Exception as error:
            self._error = error
        self._finished.set()

    def is_done(self):
        return self._finished.is_set()

    def wants_swap(self):
        return self._swap

    def move(self):
        return self._move

    def error(self):
        return self._error
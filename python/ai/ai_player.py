from ai.ai_worker import AIWorker
from ai.player import Player

class AIPlayer(Player):
    # робот жібіді

    def __init__(self, color, level):
        super().__init__(color)
        self._level = level

    def level(self):
        return self._level

    def accepts_ui_input(self):
        return False

    def take_turn(self, controller):
        worker = AIWorker(controller.engine(), self._level)
        controller.ai_started(worker)
        worker.start()
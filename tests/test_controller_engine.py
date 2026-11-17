from core.game_controller import GameController
from core.game_observer import GameObserver
from core.pybind_engine import PybindEngine


class Recorder(GameObserver):
    def __init__(self):
        self.events = []

    def on_game_changed(self, event):
        self.events.append(event)


def test_full_game_human_vs_easy_computer():
    engine = PybindEngine(think_ms=50)
    controller = GameController(engine)
    recorder = Recorder()
    controller.subscribe(recorder)
    controller.start_game(7, "hvc", "easy")

    moves = 0
    while engine.winner() is None and moves < 60:
        done = False
        for row in range(7):
            for col in range(7):
                if not done and engine.cell(row, col) == "empty":
                    assert controller.cell_clicked(row, col) is True
                    controller.wait_for_ai()
                    done = True
        moves = moves + 1

    assert engine.winner() is not None
    last = recorder.events[-1].data()
    assert last["winner"] == engine.winner()
    assert len(last["path"]) >= 7


def test_hard_computer_makes_a_move():
    engine = PybindEngine(think_ms=50)
    controller = GameController(engine)
    controller.start_game(7, "hvc", "hard")
    assert controller.cell_clicked(3, 3) is True
    assert controller.wait_for_ai() is True

    stones = 0
    for row in range(7):
        for col in range(7):
            if engine.cell(row, col) != "empty":
                stones = stones + 1
    assert stones == 2 or stones == 1
    assert controller.is_thinking() is False
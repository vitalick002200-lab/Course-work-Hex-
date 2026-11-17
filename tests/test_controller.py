import threading

import pytest

from core.game_controller import GameController
from core.game_observer import GameObserver
from fake_engine import FakeGameEngine


class Recorder(GameObserver):
    def __init__(self):
        self.events = []

    def on_game_changed(self, event):
        self.events.append(event)

    def last(self):
        return self.events[-1]

    def last_data(self):
        return self.events[-1].data()


def new_controller(engine=None):
    if engine is None:
        engine = FakeGameEngine()
    controller = GameController(engine)
    recorder = Recorder()
    controller.subscribe(recorder)
    return controller, engine, recorder


def stones_count(engine):
    return len(engine.stones)

def test_start_game_sends_started_event():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvh")

    assert len(recorder.events) == 1
    event = recorder.last()
    assert event.kind() == "started"
    data = event.data()
    assert data["size"] == 7
    assert len(data["cells"]) == 7
    assert data["cells"][3][3] == "empty"
    assert data["current"] == "red"
    assert data["winner"] is None
    assert data["path"] == []
    assert data["can_swap"] is False
    assert data["can_undo"] is False
    assert data["can_redo"] is False
    assert data["thinking"] is False


def test_unknown_mode():
    controller, engine, recorder = new_controller()
    with pytest.raises(ValueError):
        controller.start_game(7, "xyz")
    assert recorder.events == []


def test_bad_size_keeps_old_game():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvh")
    controller.cell_clicked(3, 3)

    with pytest.raises(ValueError):
        controller.start_game(5, "hvh")

    assert engine.stones == {(3, 3): "red"}
    assert controller.cell_clicked(0, 0) is True


def test_bad_level():
    controller, engine, recorder = new_controller()
    with pytest.raises(ValueError):
        controller.start_game(7, "hvc", "medium")


def test_actions_before_start():
    controller, engine, recorder = new_controller()
    assert controller.cell_clicked(0, 0) is False
    assert controller.request_swap() is False
    assert controller.undo() is False
    assert controller.redo() is False
    assert controller.poll() is False
    assert controller.wait_for_ai() is False
    assert recorder.events == []


def test_new_game_clears_history():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvh")
    controller.cell_clicked(1, 1)
    controller.start_game(9, "hvh")

    assert recorder.last().kind() == "started"
    assert recorder.last_data()["size"] == 9
    assert recorder.last_data()["can_undo"] is False
    assert controller.undo() is False


def test_several_observers():
    controller, engine, recorder = new_controller()
    other = Recorder()
    controller.subscribe(other)
    controller.start_game(7, "hvh")
    controller.cell_clicked(0, 0)

    assert len(recorder.events) == 2
    assert len(other.events) == 2

def test_clicks_alternate_players():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvh")

    assert controller.cell_clicked(3, 3) is True
    data = recorder.last_data()
    assert recorder.last().kind() == "changed"
    assert data["cells"][3][3] == "red"
    assert data["current"] == "blue"
    assert data["can_swap"] is True
    assert data["can_undo"] is True

    assert controller.cell_clicked(0, 0) is True
    data = recorder.last_data()
    assert data["cells"][0][0] == "blue"
    assert data["current"] == "red"
    assert data["can_swap"] is False


def test_bad_click_sends_error():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvh")
    controller.cell_clicked(3, 3)

    assert controller.cell_clicked(3, 3) is False
    assert recorder.last().kind() == "error"
    assert "message" in recorder.last_data()
    assert recorder.last_data()["current"] == "blue"
    assert stones_count(engine) == 1

    assert controller.cell_clicked(7, 0) is False
    assert recorder.last().kind() == "error"
    assert stones_count(engine) == 1


def test_swap():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvh")
    controller.cell_clicked(2, 3)

    assert controller.request_swap() is True
    data = recorder.last_data()
    assert data["cells"][2][3] == "empty"
    assert data["cells"][3][2] == "blue"
    assert data["current"] == "red"
    assert data["can_swap"] is False


def test_swap_not_allowed():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvh")

    assert controller.request_swap() is False
    assert recorder.last().kind() == "error"
    assert stones_count(engine) == 0


def test_undo_and_redo():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvh")
    controller.cell_clicked(1, 1)
    controller.cell_clicked(2, 2)

    assert controller.undo() is True
    data = recorder.last_data()
    assert data["cells"][2][2] == "empty"
    assert data["cells"][1][1] == "red"
    assert data["current"] == "blue"
    assert data["can_undo"] is True
    assert data["can_redo"] is True

    assert controller.undo() is True
    assert recorder.last_data()["can_undo"] is False
    assert controller.undo() is False

    assert controller.redo() is True
    assert controller.redo() is True
    assert recorder.last_data()["cells"][2][2] == "blue"
    assert recorder.last_data()["can_redo"] is False
    assert controller.redo() is False


def test_new_move_clears_redo():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvh")
    controller.cell_clicked(1, 1)
    controller.cell_clicked(2, 2)
    controller.undo()

    controller.cell_clicked(5, 5)

    assert recorder.last_data()["can_redo"] is False
    assert controller.redo() is False


def test_swap_undo_and_redo():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvh")
    controller.cell_clicked(2, 3)
    controller.request_swap()

    controller.undo()
    assert recorder.last_data()["can_swap"] is True
    assert recorder.last_data()["cells"][2][3] == "red"

    controller.redo()
    assert recorder.last_data()["cells"][3][2] == "blue"


def test_win_and_undo_after_win():
    controller, engine, recorder = new_controller()
    engine.win_count = 3
    controller.start_game(7, "hvh")
    controller.cell_clicked(0, 0)
    controller.cell_clicked(5, 5)
    controller.cell_clicked(0, 1)
    controller.cell_clicked(5, 4)
    controller.cell_clicked(0, 2)

    data = recorder.last_data()
    assert data["winner"] == "red"
    assert len(data["path"]) == 3
    assert controller.cell_clicked(6, 6) is False
    assert controller.request_swap() is False

    assert controller.undo() is True
    assert recorder.last_data()["winner"] is None
    assert recorder.last_data()["path"] == []
    assert controller.cell_clicked(0, 2) is True
    assert recorder.last_data()["winner"] == "red"

def test_computer_answers_after_human_move():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvc", "easy")

    assert controller.cell_clicked(3, 3) is True
    assert controller.is_thinking() is True
    assert recorder.last_data()["thinking"] is True

    assert controller.wait_for_ai() is True
    assert controller.is_thinking() is False
    data = recorder.last_data()
    assert recorder.last().kind() == "changed"
    assert data["thinking"] is False
    assert data["cells"][3][3] == "red"
    assert data["cells"][0][0] == "blue"
    assert data["current"] == "red"
    assert data["can_undo"] is True


def test_input_is_blocked_while_computer_thinks():
    controller, engine, recorder = new_controller()
    engine.gate = threading.Event()
    controller.start_game(7, "hvc", "easy")
    controller.cell_clicked(3, 3)

    assert controller.is_thinking() is True
    assert controller.cell_clicked(1, 1) is False
    assert controller.request_swap() is False
    assert controller.undo() is False
    assert controller.redo() is False
    assert controller.poll() is False
    with pytest.raises(RuntimeError):
        controller.start_game(7, "hvh")
    assert recorder.last_data()["can_undo"] is False
    assert recorder.last_data()["can_swap"] is False

    engine.gate.set()
    assert controller.wait_for_ai() is True
    assert controller.is_thinking() is False
    assert stones_count(engine) == 2
    assert controller.cell_clicked(1, 1) is True


def test_computer_swap():
    controller, engine, recorder = new_controller()
    engine.ai_swaps = True
    controller.start_game(7, "hvc", "hard")
    controller.cell_clicked(2, 3)
    controller.wait_for_ai()

    data = recorder.last_data()
    assert data["cells"][2][3] == "empty"
    assert data["cells"][3][2] == "blue"
    assert data["current"] == "red"


def test_undo_takes_back_a_pair():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvc", "easy")
    controller.cell_clicked(3, 3)
    controller.wait_for_ai()
    controller.cell_clicked(4, 4)
    controller.wait_for_ai()
    assert stones_count(engine) == 4

    assert controller.undo() is True
    assert stones_count(engine) == 2
    assert recorder.last_data()["current"] == "red"
    assert recorder.last_data()["can_redo"] is True

    assert controller.undo() is True
    assert stones_count(engine) == 0
    assert recorder.last_data()["can_undo"] is False

    assert controller.redo() is True
    assert stones_count(engine) == 2
    assert controller.redo() is True
    assert stones_count(engine) == 4
    assert recorder.last_data()["current"] == "red"


def test_undo_computer_swap_pair():
    controller, engine, recorder = new_controller()
    engine.ai_swaps = True
    controller.start_game(7, "hvc", "easy")
    controller.cell_clicked(2, 3)
    controller.wait_for_ai()

    controller.undo()
    assert stones_count(engine) == 0
    assert recorder.last_data()["current"] == "red"


def test_computer_error():
    controller, engine, recorder = new_controller()
    engine.fail = True
    controller.start_game(7, "hvc", "easy")
    controller.cell_clicked(3, 3)

    assert controller.wait_for_ai() is True
    assert recorder.last().kind() == "error"
    assert "AI error" in recorder.last_data()["message"]
    assert controller.is_thinking() is False


def test_computer_plays_red():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "chv", "easy")

    assert controller.is_thinking() is True
    controller.wait_for_ai()

    data = recorder.last_data()
    assert data["cells"][0][0] == "red"
    assert data["current"] == "blue"
    assert data["can_swap"] is True

    assert controller.request_swap() is True
    assert recorder.last_data()["current"] == "red"


def test_computer_plays_red_undo():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "chv", "easy")
    controller.wait_for_ai()
    controller.cell_clicked(3, 3)
    controller.wait_for_ai()

    assert controller.undo() is True
    controller.wait_for_ai()
    assert stones_count(engine) >= 1
    assert recorder.last_data()["current"] == "blue"


def test_game_over_by_computer():
    controller, engine, recorder = new_controller()
    engine.win_count = 2
    controller.start_game(7, "hvc", "easy")
    controller.cell_clicked(3, 3)
    controller.wait_for_ai()
    controller.cell_clicked(4, 4)

    assert recorder.last_data()["winner"] == "red"
    assert controller.is_thinking() is False
    assert controller.undo() is True
    assert recorder.last_data()["winner"] is None
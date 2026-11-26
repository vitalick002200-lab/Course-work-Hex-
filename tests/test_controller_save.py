import pytest

from commands.command_history import CommandHistory
from commands.place_stone_command import PlaceStoneCommand
from commands.swap_command import SwapCommand
from core.game_controller import GameController
from core.game_observer import GameObserver
from fake_engine import FakeGameEngine
from persistence.saved_game import MoveRecord, SavedGame


class Recorder(GameObserver):
    def __init__(self):
        self.events = []

    def on_game_changed(self, event):
        self.events.append(event)

    def last(self):
        return self.events[-1]


def new_controller():
    engine = FakeGameEngine()
    controller = GameController(engine)
    recorder = Recorder()
    controller.subscribe(recorder)
    return controller, engine, recorder


def test_describe():
    assert PlaceStoneCommand(None, 2, 3).describe() == ("place", 2, 3)
    assert SwapCommand(None).describe() == ("swap", None, None)


def test_history_commands_returns_copy_of_executed():
    engine = FakeGameEngine()
    engine.new_game(7)
    history = CommandHistory()
    history.run(PlaceStoneCommand(engine, 1, 1))
    history.run(SwapCommand(engine))
    history.run(PlaceStoneCommand(engine, 2, 2))
    history.undo()

    commands = history.commands()
    assert len(commands) == 2
    assert commands[0].describe() == ("place", 1, 1)
    assert commands[1].describe() == ("swap", None, None)
    commands.clear()
    assert len(history.commands()) == 2


def test_export_before_start():
    controller, engine, recorder = new_controller()
    with pytest.raises(RuntimeError):
        controller.export_game()


def test_export_game():
    controller, engine, recorder = new_controller()
    controller.start_game(9, "hvh", "hard")
    controller.cell_clicked(2, 3)
    controller.request_swap()
    controller.cell_clicked(0, 0)

    saved = controller.export_game()
    assert saved.size == 9
    assert saved.mode == "hvh"
    assert saved.level == "hard"
    assert len(saved.moves) == 3
    assert (saved.moves[0].kind, saved.moves[0].row, saved.moves[0].col) == ("place", 2, 3)
    assert saved.moves[1].kind == "swap"
    assert saved.moves[2].row == 0


def test_export_skips_undone_moves():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvh")
    controller.cell_clicked(1, 1)
    controller.cell_clicked(2, 2)
    controller.undo()
    assert len(controller.export_game().moves) == 1


def test_export_includes_computer_moves():
    controller, engine, recorder = new_controller()
    controller.start_game(7, "hvc", "easy")
    controller.cell_clicked(3, 3)
    controller.wait_for_ai()
    saved = controller.export_game()
    assert saved.mode == "hvc"
    assert len(saved.moves) == 2


def test_export_while_thinking():
    import threading
    controller, engine, recorder = new_controller()
    engine.gate = threading.Event()
    controller.start_game(7, "hvc", "easy")
    controller.cell_clicked(3, 3)
    with pytest.raises(RuntimeError):
        controller.export_game()
    engine.gate.set()
    controller.wait_for_ai()


def make_saved(mode="hvh", moves=None):
    if moves is None:
        moves = [MoveRecord("place", 2, 3), MoveRecord("swap"), MoveRecord("place", 0, 0)]
    return SavedGame(7, mode, "easy", moves)


def test_load_replays_moves():
    controller, engine, recorder = new_controller()
    controller.load_game(make_saved())

    assert recorder.last().kind() == "started"
    data = recorder.last().data()
    assert data["size"] == 7
    assert data["cells"][2][3] == "empty"
    assert data["cells"][3][2] == "blue"
    assert data["cells"][0][0] == "red"
    assert data["current"] == "blue"
    assert data["can_undo"] is True
    assert data["can_redo"] is False


def test_undo_works_after_load():
    controller, engine, recorder = new_controller()
    controller.load_game(make_saved())
    controller.undo()
    assert recorder.last().data()["cells"][0][0] == "empty"
    controller.undo()
    assert recorder.last().data()["cells"][2][3] == "red"
    assert recorder.last().data()["can_swap"] is True


def test_save_then_load_round_trip():
    controller, engine, recorder = new_controller()
    controller.start_game(8, "hvh", "easy")
    controller.cell_clicked(2, 3)
    controller.cell_clicked(4, 4)
    controller.cell_clicked(5, 5)
    saved = controller.export_game()
    before = dict(engine.stones)

    other, other_engine, other_recorder = new_controller()
    other.load_game(saved)
    assert other_engine.stones == before
    assert other_engine.board_size == 8
    assert other_engine.current == engine.current


def test_load_replaces_current_game():
    controller, engine, recorder = new_controller()
    controller.start_game(9, "hvh")
    controller.cell_clicked(8, 8)
    controller.load_game(make_saved())
    assert engine.board_size == 7
    assert (8, 8) not in engine.stones


def test_load_computer_mode_continues_with_computer():
    controller, engine, recorder = new_controller()
    saved = SavedGame(7, "hvc", "easy", [MoveRecord("place", 3, 3), MoveRecord("place", 0, 0)])
    controller.load_game(saved)
    assert controller.is_thinking() is False
    assert recorder.last().data()["current"] == "red"
    assert controller.cell_clicked(4, 4) is True
    controller.wait_for_ai()
    assert len(engine.stones) == 4


def test_load_when_computer_has_the_move():
    controller, engine, recorder = new_controller()
    saved = SavedGame(7, "hvc", "easy", [MoveRecord("place", 3, 3)])
    controller.load_game(saved)
    assert controller.is_thinking() is True
    controller.wait_for_ai()
    assert len(engine.stones) == 2


def test_load_bad_mode_keeps_old_game():
    controller, engine, recorder = new_controller()
    controller.start_game(9, "hvh")
    controller.cell_clicked(4, 4)
    controller.cell_clicked(5, 5)

    with pytest.raises(ValueError):
        controller.load_game(SavedGame(7, "xyz", "easy", []))

    assert engine.board_size == 9
    assert engine.stones == {(4, 4): "red", (5, 5): "blue"}
    assert controller.cell_clicked(0, 0) is True
    assert controller.undo() is True


def test_load_bad_size_keeps_old_game():
    controller, engine, recorder = new_controller()
    controller.start_game(9, "hvh")
    controller.cell_clicked(4, 4)
    with pytest.raises(ValueError):
        controller.load_game(SavedGame(5, "hvh", "easy", []))
    assert engine.board_size == 9
    assert engine.stones == {(4, 4): "red"}


def test_load_bad_move_keeps_old_game():
    controller, engine, recorder = new_controller()
    controller.start_game(9, "hvh")
    controller.cell_clicked(4, 4)
    controller.cell_clicked(5, 5)
    events_before = len(recorder.events)

    bad = SavedGame(7, "hvh", "easy", [MoveRecord("place", 1, 1), MoveRecord("place", 1, 1)])
    with pytest.raises(ValueError):
        controller.load_game(bad)

    assert engine.board_size == 9
    assert engine.stones == {(4, 4): "red", (5, 5): "blue"}
    assert len(recorder.events) == events_before
    assert controller.undo() is True
    assert controller.undo() is True


def test_load_bad_records():
    controller, engine, recorder = new_controller()
    with pytest.raises(ValueError):
        controller.load_game(SavedGame(7, "hvh", "easy", [MoveRecord("jump", 1, 1)]))
    with pytest.raises(ValueError):
        controller.load_game(SavedGame(7, "hvh", "easy", [MoveRecord("place", None, 1)]))
    assert controller.cell_clicked(0, 0) is False


def test_load_swap_before_first_move_is_an_error():
    controller, engine, recorder = new_controller()
    with pytest.raises(RuntimeError):
        controller.load_game(SavedGame(7, "hvh", "easy", [MoveRecord("swap")]))


def test_load_while_thinking():
    import threading
    controller, engine, recorder = new_controller()
    engine.gate = threading.Event()
    controller.start_game(7, "hvc", "easy")
    controller.cell_clicked(3, 3)
    with pytest.raises(RuntimeError):
        controller.load_game(make_saved())
    engine.gate.set()
    controller.wait_for_ai()
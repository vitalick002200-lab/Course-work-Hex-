import pytest

from commands.command import Command
from commands.command_history import CommandHistory
from commands.place_stone_command import PlaceStoneCommand
from commands.swap_command import SwapCommand
from core.game_engine import GameEngine


class FakeEngine(GameEngine):

    def __init__(self):
        self.moves = []
        self.swapped = False

    def new_game(self, size):
        self.moves = []
        self.swapped = False

    def play(self, row, col):
        if (row, col) in self.moves:
            raise ValueError("Cell is not empty")
        self.moves.append((row, col))

    def swap(self):
        self.swapped = True

    def size(self):
        return 7

    def cell(self, row, col):
        return "empty"

    def choose_move(self, level):
        return (0, 0)

    def decide_swap(self, level):
        return False

    def current_player(self):
        return "red"

    def winner(self):
        return None

    def winning_path(self):
        return []

    def can_swap(self):
        return len(self.moves) == 1 and not self.swapped

    def snapshot(self):
        return (list(self.moves), self.swapped)

    def restore(self, memento):
        self.moves = list(memento[0])
        self.swapped = memento[1]


def test_command_is_abstract():
    with pytest.raises(TypeError):
        Command()


def test_engine_is_abstract():
    with pytest.raises(TypeError):
        GameEngine()


def test_place_stone_execute_and_undo():
    engine = FakeEngine()
    command = PlaceStoneCommand(engine, 2, 3)

    command.execute()
    assert engine.moves == [(2, 3)]

    command.undo()
    assert engine.moves == []


def test_undo_before_execute():
    command = PlaceStoneCommand(FakeEngine(), 0, 0)
    with pytest.raises(RuntimeError):
        command.undo()


def test_swap_execute_and_undo():
    engine = FakeEngine()
    engine.play(0, 0)

    command = SwapCommand(engine)
    command.execute()
    assert engine.swapped is True

    command.undo()
    assert engine.swapped is False
    assert engine.moves == [(0, 0)]


def test_new_history_is_empty():
    history = CommandHistory()
    assert history.can_undo() is False
    assert history.can_redo() is False


def test_run_executes_command():
    engine = FakeEngine()
    history = CommandHistory()

    history.run(PlaceStoneCommand(engine, 1, 1))

    assert engine.moves == [(1, 1)]
    assert history.can_undo() is True
    assert history.can_redo() is False


def test_undo_and_redo():
    engine = FakeEngine()
    history = CommandHistory()
    history.run(PlaceStoneCommand(engine, 0, 0))
    history.run(PlaceStoneCommand(engine, 1, 1))

    history.undo()
    assert engine.moves == [(0, 0)]
    assert history.can_undo() is True
    assert history.can_redo() is True

    history.undo()
    assert engine.moves == []
    assert history.can_undo() is False

    history.redo()
    history.redo()
    assert engine.moves == [(0, 0), (1, 1)]
    assert history.can_redo() is False


def test_new_command_clears_redo():
    engine = FakeEngine()
    history = CommandHistory()
    history.run(PlaceStoneCommand(engine, 0, 0))
    history.run(PlaceStoneCommand(engine, 1, 1))
    history.undo()
    assert history.can_redo() is True

    history.run(PlaceStoneCommand(engine, 5, 5))

    assert history.can_redo() is False
    assert engine.moves == [(0, 0), (5, 5)]


def test_failed_command_is_not_recorded():
    engine = FakeEngine()
    history = CommandHistory()
    history.run(PlaceStoneCommand(engine, 0, 0))

    with pytest.raises(ValueError):
        history.run(PlaceStoneCommand(engine, 0, 0))

    assert history.can_undo() is True
    history.undo()
    assert engine.moves == []
    assert history.can_undo() is False


def test_undo_redo_on_empty_history():
    history = CommandHistory()
    with pytest.raises(RuntimeError):
        history.undo()
    with pytest.raises(RuntimeError):
        history.redo()


def test_swap_in_history():
    engine = FakeEngine()
    history = CommandHistory()
    history.run(PlaceStoneCommand(engine, 0, 0))
    history.run(SwapCommand(engine))
    assert engine.swapped is True

    history.undo()
    assert engine.swapped is False
    history.redo()
    assert engine.swapped is True


def test_clear():
    engine = FakeEngine()
    history = CommandHistory()
    history.run(PlaceStoneCommand(engine, 0, 0))
    history.run(PlaceStoneCommand(engine, 1, 1))
    history.undo()

    history.clear()

    assert history.can_undo() is False
    assert history.can_redo() is False
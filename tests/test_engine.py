import pytest

from commands.command_history import CommandHistory
from commands.place_stone_command import PlaceStoneCommand
from commands.swap_command import SwapCommand
from core.game_engine import GameEngine
from core.pybind_engine import PybindEngine


def new_engine(size=7):
    engine = PybindEngine(think_ms=200)
    engine.new_game(size)
    return engine


def play_red_column_win(engine):
    engine.play(0, 3)
    engine.play(0, 0)
    for i in range(1, 7):
        engine.play(i, 3)
        if i < 6:
            engine.play(i, 0)


def test_is_game_engine():
    assert isinstance(PybindEngine(), GameEngine)


def test_not_started():
    engine = PybindEngine()
    with pytest.raises(RuntimeError):
        engine.play(0, 0)
    with pytest.raises(RuntimeError):
        engine.current_player()
    with pytest.raises(RuntimeError):
        engine.snapshot()


def test_new_game():
    engine = new_engine()
    assert engine.current_player() == "red"
    assert engine.winner() is None
    assert engine.winning_path() == []
    assert engine.can_swap() is False


@pytest.mark.parametrize("size", [6, 12])
def test_bad_size(size):
    engine = PybindEngine()
    with pytest.raises(ValueError):
        engine.new_game(size)


def test_play_changes_player():
    engine = new_engine()
    engine.play(3, 3)
    assert engine.current_player() == "blue"
    assert engine.can_swap() is True


def test_bad_move():
    engine = new_engine()
    engine.play(0, 0)
    with pytest.raises(ValueError):
        engine.play(0, 0)
    with pytest.raises(ValueError):
        engine.play(7, 0)
    assert engine.current_player() == "blue"


def test_swap():
    engine = new_engine()
    engine.play(2, 3)
    engine.swap()
    assert engine.current_player() == "red"
    assert engine.can_swap() is False


def test_swap_before_first_move():
    engine = new_engine()
    with pytest.raises(RuntimeError):
        engine.swap()


def test_winner_and_path():
    engine = new_engine()
    play_red_column_win(engine)

    assert engine.winner() == "red"
    path = engine.winning_path()
    assert len(path) == 7
    assert path[0][0] == 0
    assert path[-1][0] == 6
    for pair in path:
        assert pair == (pair[0], 3)


def test_snapshot_restore():
    engine = new_engine()
    engine.play(0, 3)
    memento = engine.snapshot()

    engine.play(0, 0)
    engine.play(1, 3)
    engine.restore(memento)

    assert engine.current_player() == "blue"
    assert engine.can_swap() is True
    engine.play(0, 0)
    engine.play(1, 3)


def test_restore_after_win():
    engine = new_engine()
    engine.play(0, 3)
    early = engine.snapshot()
    engine.play(0, 0)
    for i in range(1, 7):
        engine.play(i, 3)
        if i < 6:
            engine.play(i, 0)
    assert engine.winner() == "red"

    engine.restore(early)
    assert engine.winner() is None
    assert engine.winning_path() == []


def test_new_game_resets():
    engine = new_engine()
    play_red_column_win(engine)
    engine.new_game(9)
    assert engine.winner() is None
    assert engine.current_player() == "red"
    engine.play(8, 8)


def test_restore_other_size():
    engine = new_engine(7)
    memento = engine.snapshot()
    engine.new_game(9)
    with pytest.raises(ValueError):
        engine.restore(memento)


def test_history_with_real_engine():
    engine = new_engine()
    history = CommandHistory()

    history.run(PlaceStoneCommand(engine, 2, 3))
    history.run(SwapCommand(engine))
    assert engine.current_player() == "red"
    assert engine.can_swap() is False

    history.undo()
    assert engine.current_player() == "blue"
    assert engine.can_swap() is True

    history.undo()
    assert engine.current_player() == "red"
    engine.play(2, 3)
    history.clear()

    history.run(PlaceStoneCommand(engine, 4, 4))
    history.undo()
    history.redo()
    with pytest.raises(ValueError):
        engine.play(4, 4)


def test_history_undo_after_win():
    engine = new_engine()
    history = CommandHistory()
    history.run(PlaceStoneCommand(engine, 0, 3))
    history.run(PlaceStoneCommand(engine, 0, 0))
    for i in range(1, 7):
        history.run(PlaceStoneCommand(engine, i, 3))
        if i < 6:
            history.run(PlaceStoneCommand(engine, i, 0))
    assert engine.winner() == "red"

    history.undo()
    assert engine.winner() is None
    history.redo()
    assert engine.winner() == "red"


def test_bad_think_time():
    with pytest.raises(ValueError):
        PybindEngine(think_ms=-1)


def test_size():
    assert new_engine(7).size() == 7
    assert new_engine(11).size() == 11


def test_cell():
    engine = new_engine()
    assert engine.cell(2, 3) == "empty"

    engine.play(2, 3)
    engine.play(4, 4)
    assert engine.cell(2, 3) == "red"
    assert engine.cell(4, 4) == "blue"
    assert engine.cell(0, 0) == "empty"


def test_cell_after_swap():
    engine = new_engine()
    engine.play(2, 3)
    engine.swap()
    assert engine.cell(2, 3) == "empty"
    assert engine.cell(3, 2) == "blue"


@pytest.mark.parametrize("row, col", [(7, 0), (0, 7), (-1, 0), (0, -1)])
def test_cell_outside(row, col):
    engine = new_engine()
    with pytest.raises(ValueError):
        engine.cell(row, col)


@pytest.mark.parametrize("level", ["easy", "hard"])
def test_choose_move(level):
    engine = new_engine()
    row, col = engine.choose_move(level)
    assert 0 <= row < 7
    assert 0 <= col < 7
    assert engine.cell(row, col) == "empty"
    engine.play(row, col)
    assert engine.cell(row, col) == "red"


@pytest.mark.parametrize("level", ["easy", "hard"])
def test_choose_move_does_not_change_game(level):
    engine = new_engine()
    engine.play(3, 3)

    engine.choose_move(level)

    assert engine.current_player() == "blue"
    assert engine.can_swap() is True
    assert engine.cell(3, 3) == "red"


@pytest.mark.parametrize("level", ["easy", "hard"])
def test_takes_winning_move(level):
    engine = new_engine()
    engine.play(0, 3)
    engine.play(0, 0)
    for i in range(1, 6):
        engine.play(i, 3)
        engine.play(i, 0)

    row, col = engine.choose_move(level)
    engine.play(row, col)
    assert engine.winner() == "red"


def test_unknown_level():
    engine = new_engine()
    with pytest.raises(ValueError):
        engine.choose_move("medium")
    with pytest.raises(ValueError):
        engine.decide_swap("medium")


def test_ai_not_started():
    engine = PybindEngine(think_ms=200)
    with pytest.raises(RuntimeError):
        engine.choose_move("easy")
    with pytest.raises(RuntimeError):
        engine.decide_swap("easy")


def test_choose_move_after_win():
    engine = new_engine()
    play_red_column_win(engine)
    with pytest.raises(RuntimeError):
        engine.choose_move("easy")


@pytest.mark.parametrize("level", ["easy", "hard"])
def test_decide_swap(level):
    center = new_engine()
    center.play(3, 3)
    assert center.decide_swap(level) is True

    corner = new_engine()
    corner.play(0, 0)
    assert corner.decide_swap(level) is False


def test_ai_plays_whole_game():
    engine = new_engine()
    moves = 0
    while engine.winner() is None and moves < 60:
        if engine.can_swap() and engine.decide_swap("easy"):
            engine.swap()
        else:
            row, col = engine.choose_move("easy")
            engine.play(row, col)
        moves += 1
    assert engine.winner() in ("red", "blue")
    assert len(engine.winning_path()) >= 7
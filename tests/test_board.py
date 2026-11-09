import pytest

import hexcore
from hexcore import Board, Cell, Player, Position


def test_new_board_is_empty():
    board = Board(7)
    assert board.size == 7
    assert board.empty_count() == 49
    assert len(board.empty_positions()) == 49


def test_wrong_size():
    with pytest.raises(ValueError):
        Board(0)
    with pytest.raises(ValueError):
        Board(100)


def test_place_and_read():
    board = Board(7)
    board.place(Position(3, 4), Player.Red)
    assert board.at(Position(3, 4)) == Cell.Red
    assert not board.is_empty(Position(3, 4))
    assert board.empty_count() == 48


def test_place_on_occupied_cell():
    board = Board(7)
    board.place(Position(1, 1), Player.Red)
    with pytest.raises(ValueError):
        board.place(Position(1, 1), Player.Blue)
    assert board.at(Position(1, 1)) == Cell.Red


def test_outside_the_board():
    board = Board(7)
    with pytest.raises(IndexError):
        board.at(Position(7, 0))
    with pytest.raises(IndexError):
        board.place(Position(-1, 0), Player.Red)


def test_clear():
    board = Board(7)
    board.place(Position(2, 2), Player.Blue)
    board.clear(Position(2, 2))
    assert board.is_empty(Position(2, 2))


def test_neighbors_count():
    board = Board(7)
    assert len(board.neighbors(Position(3, 3))) == 6
    assert len(board.neighbors(Position(0, 0))) == 2
    assert len(board.neighbors(Position(0, 6))) == 3
    assert len(board.neighbors(Position(0, 3))) == 4


def coords(positions):
    # Перетворює список Position на відсортований список пар (ряд, стовпець)
    result = []
    for pos in positions:
        result.append((pos.row, pos.col))
    result.sort()
    return result


def test_neighbors_of_inner_cell():
    board = Board(7)
    expected = [(2, 3), (2, 4), (3, 2), (3, 4), (4, 2), (4, 3)]
    assert coords(board.neighbors(Position(3, 3))) == expected


def test_position_equality():
    assert Position(1, 2) == Position(1, 2)
    assert Position(1, 2) != Position(2, 1)
    assert Position(1, 2).row == 1
    assert Position(1, 2).col == 2


def test_board_equality():
    a = Board(5)
    b = Board(5)
    assert a == b
    a.place(Position(0, 0), Player.Red)
    assert a != b


def test_opponent():
    assert hexcore.opponent(Player.Red) == Player.Blue
    assert hexcore.opponent(Player.Blue) == Player.Red


def test_detector_red_column_wins():
    board = Board(5)
    detector = hexcore.BfsDetector()
    for row in range(5):
        board.place(Position(row, 2), Player.Red)
    assert detector.has_won(board, Player.Red)
    assert not detector.has_won(board, Player.Blue)
    assert len(detector.winning_path(board, Player.Red)) == 5


def test_detector_empty_board():
    board = Board(5)
    detector = hexcore.BfsDetector()
    assert not detector.has_won(board, Player.Red)
    assert detector.winning_path(board, Player.Red) == []
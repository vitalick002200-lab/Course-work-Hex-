import gc

import pytest

import hexcore

def new_game(size = 7):
    detector = hexcore.BfsDetector()
    return hexcore.Game(size, detector)

def pos(row, col):
    return hexcore.Position(row, col)

def play_red_column_win(game):
    game.play(pos(0, 3))
    game.play(pos(0, 0))
    for i in range(1, 7):
        game.play(pos(i, 3))
        if i < 6:
            game.play(pos(i, 0))

def test_new_game():
    game = new_game()
    assert game.current_player() == hexcore.Player.Red
    assert game.winner() is None
    assert game.can_swap() is False
    assert len(game.legal_moves()) == 49
    assert game.state_id() == hexcore.STATE_OPENING
 
 
@pytest.mark.parametrize("size", [6, 12])
def test_bad_size(size):
    detector = hexcore.BfsDetector()
    with pytest.raises(ValueError):
        hexcore.Game(size, detector)
 
 
def test_detector_stays_alive():
    game = hexcore.Game(7, hexcore.BfsDetector())
    gc.collect()
    play_red_column_win(game)
    assert game.winner() == hexcore.Player.Red
 
 
def test_swap():
    game = new_game()
    game.play(pos(2, 3))
    assert game.current_player() == hexcore.Player.Blue
    assert game.can_swap() is True
 
    game.swap()
    board = game.board()
    assert board.is_empty(pos(2, 3))
    assert board.at(pos(3, 2)) == hexcore.Cell.Blue
    assert game.current_player() == hexcore.Player.Red
    assert game.can_swap() is False
    assert len(game.legal_moves()) == 48
    assert game.state_id() == hexcore.STATE_PLAYING
 
 
def test_no_swap():
    game = new_game()
    game.play(pos(0, 0))
    game.play(pos(1, 1))
    assert game.board().at(pos(1, 1)) == hexcore.Cell.Blue
    assert game.current_player() == hexcore.Player.Red
    assert game.can_swap() is False
    with pytest.raises(RuntimeError):
        game.swap()
 
 
def test_swap_before_first_move():
    game = new_game()
    with pytest.raises(RuntimeError):
        game.swap()
 
 
def test_bad_moves():
    game = new_game()
    game.play(pos(0, 0))
    with pytest.raises(ValueError):
        game.play(pos(0, 0))
    with pytest.raises(ValueError):
        game.play(pos(7, 0))
    with pytest.raises(ValueError):
        game.play(pos(-1, 2))
    assert game.current_player() == hexcore.Player.Blue
 
 
def test_red_wins():
    game = new_game()
    play_red_column_win(game)
    assert game.winner() == hexcore.Player.Red
    assert game.state_id() == hexcore.STATE_FINISHED
    assert game.legal_moves() == []
    assert game.can_swap() is False
    with pytest.raises(RuntimeError):
        game.play(pos(6, 6))
 
 
def test_board_is_a_copy():
    game = new_game()
    board = game.board()
    game.play(pos(0, 0))
    assert board.is_empty(pos(0, 0))
    assert not game.board().is_empty(pos(0, 0))
 
 
def test_memento_restore():
    game = new_game()
    game.play(pos(0, 3))
    memento = game.create_memento()
 
    game.play(pos(0, 0))
    game.play(pos(1, 3))
    game.restore(memento)
 
    assert game.board().at(pos(0, 3)) == hexcore.Cell.Red
    assert game.board().is_empty(pos(0, 0))
    assert game.board().is_empty(pos(1, 3))
    assert game.current_player() == hexcore.Player.Blue
    assert game.can_swap() is True
    assert game.state_id() == hexcore.STATE_SWAP_CHOICE
 
    game.swap()
    assert game.board().at(pos(3, 0)) == hexcore.Cell.Blue
 
 
def test_memento_properties():
    game = new_game()
    game.play(pos(0, 3))
    memento = game.create_memento()
    assert memento.current == hexcore.Player.Blue
    assert memento.state_id == hexcore.STATE_SWAP_CHOICE
    assert memento.board.at(pos(0, 3)) == hexcore.Cell.Red
 
 
def test_memento_from_finished_game():
    game = new_game()
    game.play(pos(0, 3))
    early = game.create_memento()
    game.play(pos(0, 0))
    for i in range(1, 7):
        game.play(pos(i, 3))
        if i < 6:
            game.play(pos(i, 0))
    finished = game.create_memento()
 
    game.restore(early)
    assert game.winner() is None
    game.play(pos(5, 5))
    assert game.board().at(pos(5, 5)) == hexcore.Cell.Blue
 
    game.restore(finished)
    assert game.winner() == hexcore.Player.Red
    assert game.state_id() == hexcore.STATE_FINISHED
 
 
def test_memento_other_size():
    small = new_game(7)
    big = new_game(9)
    with pytest.raises(ValueError):
        big.restore(small.create_memento())
 
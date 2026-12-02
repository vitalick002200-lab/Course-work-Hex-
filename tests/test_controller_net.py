import socket
import time

import pytest

from core.game_controller import GameController
from core.game_observer import GameObserver
from fake_engine import FakeGameEngine
from net.connection import Connection
from net.net_message import MOVE, SWAP, NetMessage
from persistence.saved_game import SavedGame


class Recorder(GameObserver):
    def __init__(self):
        self.events = []

    def on_game_changed(self, event):
        self.events.append(event)

    def last(self):
        return self.events[-1]

    def last_data(self):
        return self.events[-1].data()


class Side:
    def __init__(self):
        self.engine = FakeGameEngine()
        self.controller = GameController(self.engine)
        self.recorder = Recorder()
        self.controller.subscribe(self.recorder)


def start_pair(size=7):
    host = Side()
    guest = Side()
    first, second = socket.socketpair()
    host.controller.start_network_game(size, Connection(first), True)
    guest.controller.start_network_game(size, Connection(second), False)
    return host, guest


def pump(*sides):
    for i in range(10):
        time.sleep(0.02)
        for side in sides:
            side.controller.poll()


def wait_until(sides, condition, seconds=3.0):
    end = time.time() + seconds
    while time.time() < end:
        for side in sides:
            side.controller.poll()
        if condition():
            return True
        time.sleep(0.01)
    return condition()


def test_start_network_game():
    host, guest = start_pair(9)
    assert host.recorder.last().kind() == "started"
    assert host.recorder.last_data()["size"] == 9
    assert host.recorder.last_data()["you"] == "red"
    assert guest.recorder.last_data()["you"] == "blue"
    assert host.recorder.last_data()["network"] is True
    assert host.recorder.last_data()["connected"] is True
    assert host.recorder.last_data()["waiting"] is False
    assert host.recorder.last_data()["request"] is None


def test_non_network_events_have_no_you():
    side = Side()
    side.controller.start_game(7, "hvh")
    data = side.recorder.last_data()
    assert data["you"] is None
    assert data["network"] is False


def test_start_game_rejects_network_modes():
    side = Side()
    with pytest.raises(ValueError):
        side.controller.start_game(7, "host")
    with pytest.raises(ValueError):
        side.controller.start_game(7, "join")


def test_bad_size_closes_connection():
    side = Side()
    first, second = socket.socketpair()
    connection = Connection(first)
    with pytest.raises(ValueError):
        side.controller.start_network_game(5, connection, True)
    assert connection.is_closed() is True
    second.close()


def test_moves_are_sent_to_the_opponent():
    host, guest = start_pair()
    assert host.controller.cell_clicked(3, 3) is True
    assert wait_until([host, guest], lambda: (3, 3) in guest.engine.stones)
    assert guest.engine.stones[(3, 3)] == "red"
    assert guest.recorder.last_data()["current"] == "blue"

    assert guest.controller.cell_clicked(0, 0) is True
    assert wait_until([host, guest], lambda: (0, 0) in host.engine.stones)
    assert host.engine.stones[(0, 0)] == "blue"
    assert host.recorder.last_data()["current"] == "red"


def test_not_your_turn():
    host, guest = start_pair()
    assert guest.controller.cell_clicked(1, 1) is False
    pump(host, guest)
    assert host.engine.stones == {}
    assert guest.engine.stones == {}

    host.controller.cell_clicked(3, 3)
    assert host.controller.cell_clicked(2, 2) is False
    pump(host, guest)
    assert len(guest.engine.stones) == 1


def test_bad_click_is_not_sent():
    host, guest = start_pair()
    host.controller.cell_clicked(3, 3)
    wait_until([host, guest], lambda: len(guest.engine.stones) == 1)
    guest.controller.cell_clicked(3, 3)
    assert guest.recorder.last().kind() == "error"
    pump(host, guest)
    assert len(host.engine.stones) == 1


def test_swap():
    host, guest = start_pair()
    host.controller.cell_clicked(2, 3)
    assert wait_until([host, guest], lambda: guest.recorder.last_data()["can_swap"])

    assert guest.controller.request_swap() is True
    assert wait_until([host, guest], lambda: host.recorder.last_data()["cells"][3][2] == "blue")
    data = host.recorder.last_data()
    assert data["cells"][2][3] == "empty"
    assert data["current"] == "red"
    assert guest.recorder.last_data()["cells"][3][2] == "blue"


def test_win_is_shown_on_both_sides():
    host, guest = start_pair()
    host.engine.win_count = 2
    guest.engine.win_count = 2
    host.controller.cell_clicked(0, 0)
    wait_until([host, guest], lambda: len(guest.engine.stones) == 1)
    guest.controller.cell_clicked(5, 5)
    wait_until([host, guest], lambda: len(host.engine.stones) == 2)
    host.controller.cell_clicked(0, 1)
    assert wait_until([host, guest], lambda: guest.recorder.last_data()["winner"] == "red")
    assert host.recorder.last_data()["winner"] == "red"
    assert guest.controller.cell_clicked(6, 6) is False


def test_undo_accepted():
    host, guest = start_pair()
    host.controller.cell_clicked(1, 1)
    wait_until([host, guest], lambda: len(guest.engine.stones) == 1)

    assert host.controller.undo() is True
    assert host.recorder.last_data()["waiting"] is True
    assert host.recorder.last_data()["can_undo"] is False
    assert host.controller.cell_clicked(2, 2) is False

    assert wait_until([host, guest], lambda: guest.controller.incoming_request() == "undo")
    assert guest.recorder.last_data()["request"] == "undo"
    assert guest.controller.cell_clicked(4, 4) is False

    assert guest.controller.answer_request(True) is True
    assert guest.engine.stones == {}
    assert wait_until([host, guest], lambda: host.engine.stones == {})
    assert host.recorder.last_data()["waiting"] is False
    assert host.recorder.last_data()["can_redo"] is True
    assert guest.controller.incoming_request() is None


def test_undo_declined():
    host, guest = start_pair()
    host.controller.cell_clicked(1, 1)
    wait_until([host, guest], lambda: len(guest.engine.stones) == 1)
    host.controller.undo()
    wait_until([host, guest], lambda: guest.controller.incoming_request() == "undo")

    guest.controller.answer_request(False)
    assert wait_until([host, guest], lambda: host.recorder.last().kind() == "error")
    assert "declined" in host.recorder.last_data()["message"]
    assert len(host.engine.stones) == 1
    assert len(guest.engine.stones) == 1
    assert host.recorder.last_data()["waiting"] is False
    assert guest.controller.cell_clicked(4, 4) is True


def test_redo_needs_agreement():
    host, guest = start_pair()
    host.controller.cell_clicked(1, 1)
    wait_until([host, guest], lambda: len(guest.engine.stones) == 1)
    host.controller.undo()
    wait_until([host, guest], lambda: guest.controller.incoming_request() == "undo")
    guest.controller.answer_request(True)
    wait_until([host, guest], lambda: host.engine.stones == {})

    assert guest.controller.redo() is True
    assert wait_until([host, guest], lambda: host.controller.incoming_request() == "redo")
    host.controller.answer_request(True)
    assert len(host.engine.stones) == 1
    assert wait_until([host, guest], lambda: len(guest.engine.stones) == 1)
    assert guest.recorder.last_data()["current"] == "blue"


def test_undo_without_history():
    host, guest = start_pair()
    assert host.controller.undo() is False
    assert host.controller.redo() is False
    assert host.controller.answer_request(True) is False


def test_second_request_is_refused_while_waiting():
    host, guest = start_pair()
    host.controller.cell_clicked(1, 1)
    wait_until([host, guest], lambda: len(guest.engine.stones) == 1)
    host.controller.undo()
    assert host.controller.undo() is False


def test_crossing_requests_are_declined():
    host, guest = start_pair()
    host.controller.cell_clicked(1, 1)
    wait_until([host, guest], lambda: len(guest.engine.stones) == 1)
    guest.controller.cell_clicked(2, 2)
    wait_until([host, guest], lambda: len(host.engine.stones) == 2)

    host.controller.undo()
    guest.controller.undo()
    pump(host, guest)
    assert host.controller.incoming_request() is None
    assert guest.controller.incoming_request() is None
    assert len(host.engine.stones) == 2
    assert len(guest.engine.stones) == 2
    assert host.controller.cell_clicked(3, 3) is True


def test_connection_lost():
    host, guest = start_pair()
    guest.controller.start_game(7, "hvh")

    assert wait_until([host, guest], lambda: host.recorder.last().kind() == "error")
    assert "Connection lost" in host.recorder.last_data()["message"]
    assert host.recorder.last_data()["connected"] is False
    assert host.recorder.last_data()["can_undo"] is False
    assert host.controller.cell_clicked(1, 1) is False
    assert host.controller.undo() is False


def test_start_new_game_leaves_network():
    host, guest = start_pair()
    host.controller.start_game(7, "hvh")
    assert host.recorder.last_data()["network"] is False
    assert host.controller.cell_clicked(1, 1) is True
    assert host.controller.cell_clicked(2, 2) is True


def test_bad_move_from_opponent():
    host = Side()
    first, second = socket.socketpair()
    host.controller.start_network_game(7, Connection(first), True)
    raw = Connection(second)
    raw.send(NetMessage(MOVE, row=1, col=1))
    assert wait_until([host], lambda: host.recorder.last().kind() == "error")
    assert "Unexpected move" in host.recorder.last_data()["message"]
    assert host.engine.stones == {}
    assert host.recorder.last_data()["connected"] is False


def test_illegal_move_from_opponent():
    host = Side()
    first, second = socket.socketpair()
    host.controller.start_network_game(7, Connection(first), True)
    host.controller.cell_clicked(3, 3)
    raw = Connection(second)
    raw.send(NetMessage(MOVE, row=3, col=3))
    assert wait_until([host], lambda: host.recorder.last().kind() == "error")
    assert "Bad move" in host.recorder.last_data()["message"]
    assert len(host.engine.stones) == 1


def test_unexpected_swap_from_opponent():
    host = Side()
    first, second = socket.socketpair()
    host.controller.start_network_game(7, Connection(first), True)
    raw = Connection(second)
    raw.send(NetMessage(SWAP))
    assert wait_until([host], lambda: host.recorder.last().kind() == "error")
    assert "Unexpected swap" in host.recorder.last_data()["message"]


def test_unknown_request_from_opponent():
    host = Side()
    first, second = socket.socketpair()
    host.controller.start_network_game(7, Connection(first), True)
    raw = Connection(second)
    raw.send(NetMessage("request", action="format"))
    assert wait_until([host], lambda: host.recorder.last().kind() == "error")
    assert "Unknown request" in host.recorder.last_data()["message"]


def test_network_game_is_not_saved_or_loaded():
    host, guest = start_pair()
    with pytest.raises(RuntimeError):
        host.controller.export_game()
    with pytest.raises(RuntimeError):
        host.controller.load_game(SavedGame(7, "hvh", "easy", []))
    assert host.controller.cell_clicked(1, 1) is True


def test_saved_network_mode_is_rejected():
    side = Side()
    side.controller.start_game(7, "hvh")
    with pytest.raises(ValueError):
        side.controller.load_game(SavedGame(7, "host", "easy", []))
    assert side.controller.cell_clicked(1, 1) is True
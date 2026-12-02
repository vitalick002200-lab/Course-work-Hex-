import time

from core.game_controller import GameController
from core.pybind_engine import PybindEngine
from net.lobby import HostLobby, JoinLobby


def wait_until(condition, seconds=3.0):
    end = time.time() + seconds
    while time.time() < end:
        if condition():
            return True
        time.sleep(0.01)
    return condition()


def board_of(engine):
    cells = []
    for row in range(engine.size()):
        for col in range(engine.size()):
            cells.append(engine.cell(row, col))
    return cells


def test_network_game_with_real_engine_and_sockets():
    host_lobby = HostLobby(0, 8)
    guest_lobby = JoinLobby("127.0.0.1", host_lobby.port())
    assert wait_until(lambda: host_lobby.is_ready() and guest_lobby.is_ready())

    host_engine = PybindEngine(think_ms=50)
    guest_engine = PybindEngine(think_ms=50)
    host = GameController(host_engine)
    guest = GameController(guest_engine)
    host.start_network_game(host_lobby.size(), host_lobby.connection(), True)
    guest.start_network_game(guest_lobby.size(), guest_lobby.connection(), False)
    assert guest_engine.size() == 8

    assert host.cell_clicked(2, 3) is True
    assert wait_until(lambda: guest.poll() or guest_engine.cell(2, 3) == "red")
    assert guest.request_swap() is True
    assert wait_until(lambda: host.poll() or host_engine.cell(3, 2) == "blue")
    assert host_engine.cell(2, 3) == "empty"
    assert host.cell_clicked(0, 0) is True
    assert wait_until(lambda: guest.poll() or guest_engine.cell(0, 0) == "red")

    assert board_of(host_engine) == board_of(guest_engine)
    assert host_engine.current_player() == guest_engine.current_player() == "blue"

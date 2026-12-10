import socket
import time

import pytest

from core.game_controller import GameController
from core.game_observer import GameObserver
from fake_engine import FakeGameEngine
from net.connection import Connection
from net.lobby import HostLobby, JoinLobby
from net.net_message import TIMEOUT, NetMessage
from persistence.game_storage import GameStorage
from persistence.saved_game import MoveRecord, SavedGame
from test_chess_clock import FakeTime


class Recorder(GameObserver):
    def __init__(self):
        self.events = []

    def on_game_changed(self, event):
        self.events.append(event)

    def last(self):
        return self.events[-1]

    def last_data(self):
        return self.events[-1].data()

    def kinds(self):
        result = []
        for event in self.events:
            result.append(event.kind())
        return result


class Side:
    def __init__(self, now):
        self.engine = FakeGameEngine()
        self.controller = GameController(self.engine, now=now)
        self.recorder = Recorder()
        self.controller.subscribe(self.recorder)


def hvh(limit=300, size=7):
    now = FakeTime()
    side = Side(now)
    side.controller.start_game(size, "hvh", "easy", limit)
    return side, now


# --- початок партії ---

def test_game_without_clock():
    side = Side(FakeTime())
    side.controller.start_game(7, "hvh")
    data = side.recorder.last_data()
    assert data["clock"] is None
    assert data["paused"] is False
    assert data["reason"] is None


def test_clock_in_started_event():
    side, now = hvh(300)
    data = side.recorder.last_data()
    assert data["clock"]["red"] == 300
    assert data["clock"]["blue"] == 300
    assert data["clock"]["running"] == "red"


def test_clock_is_only_for_human_games():
    side = Side(FakeTime())
    with pytest.raises(ValueError):
        side.controller.start_game(7, "hvc", "easy", 60)
    with pytest.raises(ValueError):
        side.controller.start_game(7, "chv", "easy", 60)
    with pytest.raises(ValueError):
        side.controller.start_game(7, "hvh", "easy", -1)


def test_bad_clock_keeps_old_game():
    side, now = hvh(300)
    side.controller.cell_clicked(1, 1)
    with pytest.raises(ValueError):
        side.controller.start_game(7, "hvc", "easy", 60)
    assert side.engine.stones == {(1, 1): "red"}


# --- хід часу ---

def test_clock_switches_after_moves():
    side, now = hvh(300)
    now.pass_seconds(20)
    assert side.controller.cell_clicked(1, 1) is True
    assert side.recorder.last_data()["clock"]["running"] == "blue"
    now.pass_seconds(5)
    assert side.controller.cell_clicked(2, 2) is True
    data = side.recorder.last_data()
    assert data["clock"]["running"] == "red"
    assert data["clock"]["red"] == 280
    assert data["clock"]["blue"] == 295


def test_swap_switches_clock():
    side, now = hvh(300)
    side.controller.cell_clicked(2, 3)
    now.pass_seconds(7)
    assert side.controller.request_swap() is True
    data = side.recorder.last_data()
    assert data["clock"]["running"] == "red"
    assert data["clock"]["blue"] == 293


def test_tick_events_once_per_second():
    side, now = hvh(300)
    count = len(side.recorder.events)
    side.controller.poll()
    assert side.recorder.last().kind() == "tick"
    assert len(side.recorder.events) == count + 1
    # Той самий момент: нового tick немає.
    side.controller.poll()
    side.controller.poll()
    assert len(side.recorder.events) == count + 1
    now.pass_seconds(1)
    side.controller.poll()
    assert len(side.recorder.events) == count + 2
    assert side.recorder.last_data()["clock"]["red"] == 299


def test_no_tick_without_clock():
    side = Side(FakeTime())
    side.controller.start_game(7, "hvh")
    count = len(side.recorder.events)
    assert side.controller.poll() is False
    assert len(side.recorder.events) == count


def test_undo_does_not_give_time_back():
    side, now = hvh(300)
    now.pass_seconds(30)
    side.controller.cell_clicked(1, 1)
    now.pass_seconds(10)
    assert side.controller.undo() is True
    data = side.recorder.last_data()
    assert data["clock"]["red"] == 270
    assert data["clock"]["blue"] == 290
    assert data["clock"]["running"] == "red"
    assert side.controller.redo() is True
    assert side.recorder.last_data()["clock"]["running"] == "blue"


def test_win_on_board_stops_clock():
    side, now = hvh(300)
    side.engine.win_count = 1
    side.controller.cell_clicked(0, 0)
    side.controller.cell_clicked(5, 5)
    side.controller.cell_clicked(0, 1)  # підставний рушій: перемога з третього ходу
    assert side.recorder.last_data()["winner"] == "red"
    assert side.recorder.last_data()["reason"] is None
    assert side.recorder.last_data()["clock"]["running"] is None
    now.pass_seconds(1000)
    assert side.controller.poll() is False


# --- вичерпання часу ---

def test_timeout_means_loss():
    side, now = hvh(60)
    side.controller.cell_clicked(1, 1)  # червоні ходять, годинник синіх
    now.pass_seconds(61)
    assert side.controller.poll() is True
    data = side.recorder.last_data()
    assert side.recorder.last().kind() == "changed"
    assert data["winner"] == "red"
    assert data["reason"] == "timeout"
    assert data["clock"]["blue"] == 0
    assert data["clock"]["running"] is None


def test_actions_are_blocked_after_timeout():
    side, now = hvh(60)
    side.controller.cell_clicked(1, 1)
    now.pass_seconds(61)
    side.controller.poll()
    assert side.controller.cell_clicked(5, 5) is False
    assert side.controller.request_swap() is False
    assert side.controller.undo() is False
    assert side.controller.redo() is False
    assert side.recorder.last_data()["can_undo"] is False
    assert side.recorder.last_data()["can_swap"] is False
    assert side.engine.stones == {(1, 1): "red"}
    # Далі нічого не змінюється.
    now.pass_seconds(100)
    assert side.controller.poll() is False


def test_click_after_expiry_is_noticed_without_poll():
    side, now = hvh(60)
    now.pass_seconds(61)  # у червоних вийшов час, хоча poll ще не викликали
    assert side.controller.cell_clicked(1, 1) is False
    assert side.engine.stones == {}
    assert side.recorder.last_data()["winner"] == "blue"
    assert side.recorder.last_data()["reason"] == "timeout"


def test_new_game_after_timeout():
    side, now = hvh(60)
    now.pass_seconds(61)
    side.controller.poll()
    side.controller.start_game(7, "hvh", "easy", 120)
    data = side.recorder.last_data()
    assert data["winner"] is None
    assert data["reason"] is None
    assert data["clock"]["red"] == 120
    assert side.controller.cell_clicked(1, 1) is True


# --- збереження і завантаження ---

def test_export_contains_clock():
    side, now = hvh(300)
    side.controller.cell_clicked(1, 1)
    now.pass_seconds(30)
    saved = side.controller.export_game()
    assert saved.time_limit == 300
    assert saved.red_left == 300
    assert saved.blue_left == 270


def test_export_without_clock():
    side = Side(FakeTime())
    side.controller.start_game(7, "hvh")
    saved = side.controller.export_game()
    assert saved.time_limit is None
    assert saved.red_left is None


def test_load_waits_for_confirmation():
    side, now = hvh(300)
    side.controller.cell_clicked(1, 1)
    now.pass_seconds(30)
    saved = side.controller.export_game()

    other = Side(FakeTime())
    other.controller.load_game(saved)
    assert other.controller.is_paused() is True
    data = other.recorder.last_data()
    assert other.recorder.last().kind() == "started"
    assert data["paused"] is True
    assert data["clock"]["running"] is None
    assert data["clock"]["blue"] == 270
    assert data["clock"]["red"] == 300
    assert other.engine.stones == {(1, 1): "red"}

    # Поки не підтвердили, дії заблоковані і час стоїть.
    assert other.controller.cell_clicked(2, 2) is False
    assert other.controller.undo() is False


def test_resume_starts_clock():
    side, now = hvh(300)
    side.controller.cell_clicked(1, 1)
    now.pass_seconds(30)
    saved = side.controller.export_game()

    later = FakeTime()
    other = Side(later)
    other.controller.load_game(saved)
    later.pass_seconds(500)  # час під час паузи не йде
    assert other.controller.poll() is False
    assert other.controller.resume_clock() is True
    assert other.controller.is_paused() is False
    assert other.controller.resume_clock() is False
    data = other.recorder.last_data()
    assert data["paused"] is False
    assert data["clock"]["running"] == "blue"
    assert data["clock"]["blue"] == 270

    later.pass_seconds(20)
    assert other.controller.cell_clicked(2, 2) is True
    assert other.recorder.last_data()["clock"]["blue"] == 250
    # Скасування працює і після завантаження.
    assert other.controller.undo() is True


def test_load_through_file(tmp_path):
    side, now = hvh(180)
    side.controller.cell_clicked(1, 1)
    side.controller.cell_clicked(2, 2)
    now.pass_seconds(15)
    path = str(tmp_path / "timed.json")
    GameStorage().save(path, side.controller.export_game())

    other = Side(FakeTime())
    other.controller.load_game(GameStorage().load(path))
    data = other.recorder.last_data()
    assert data["clock"]["red"] == 165
    assert data["clock"]["blue"] == 180
    assert data["current"] == "red"


def test_load_game_without_clock_has_no_pause():
    side = Side(FakeTime())
    side.controller.start_game(7, "hvh")
    saved = side.controller.export_game()
    side.controller.load_game(saved)
    assert side.controller.is_paused() is False
    assert side.recorder.last_data()["clock"] is None
    assert side.controller.cell_clicked(1, 1) is True


def test_load_old_version_file():
    side = Side(FakeTime())
    saved = SavedGame(7, "hvh", "easy", [MoveRecord("place", 1, 1)])
    saved.version = 1
    side.controller.load_game(saved)
    assert side.recorder.last_data()["clock"] is None
    assert side.engine.stones == {(1, 1): "red"}


def test_load_game_finished_by_time():
    saved = SavedGame(7, "hvh", "easy", [MoveRecord("place", 1, 1)], 60, 40, 0)
    side = Side(FakeTime())
    side.controller.load_game(saved)
    data = side.recorder.last_data()
    assert side.controller.is_paused() is False
    assert data["winner"] == "red"
    assert data["reason"] == "timeout"
    assert side.controller.cell_clicked(2, 2) is False


def test_export_after_timeout_loads_as_timeout():
    side, now = hvh(60)
    side.controller.cell_clicked(1, 1)
    now.pass_seconds(61)
    side.controller.poll()
    saved = side.controller.export_game()
    assert saved.blue_left == 0

    other = Side(FakeTime())
    other.controller.load_game(saved)
    assert other.recorder.last_data()["winner"] == "red"
    assert other.recorder.last_data()["reason"] == "timeout"


def test_bad_clock_in_save_keeps_old_game():
    side, now = hvh(300)
    side.controller.cell_clicked(1, 1)
    bad_games = [
        SavedGame(7, "hvh", "easy", [], 60, None, 30),
        SavedGame(7, "hvh", "easy", [], 60, 30, None),
        SavedGame(7, "hvh", "easy", [], 60, -1, 30),
        SavedGame(7, "hvh", "easy", [], 60, 30, 61),
        SavedGame(7, "hvc", "easy", [], 60, 30, 30),
    ]
    for bad in bad_games:
        with pytest.raises(ValueError):
            side.controller.load_game(bad)
        # Попередня партія на місці і годинник іде далі (не на паузі).
        assert side.controller.is_paused() is False
        assert side.engine.stones == {(1, 1): "red"}
    assert side.recorder.last_data()["clock"]["running"] == "blue"
    assert side.controller.cell_clicked(2, 2) is True


def test_failed_load_restores_clock_running():
    side, now = hvh(300)
    side.controller.cell_clicked(1, 1)
    bad = SavedGame(7, "hvh", "easy", [MoveRecord("place", 99, 99)], 300, 300, 300)
    with pytest.raises(ValueError):
        side.controller.load_game(bad)
    assert side.controller.is_paused() is False
    assert side.controller.cell_clicked(2, 2) is True


# --- мережа ---

def wait_until(sides, condition, seconds=3.0):
    end = time.time() + seconds
    while time.time() < end:
        for side in sides:
            side.controller.poll()
        if condition():
            return True
        time.sleep(0.01)
    return condition()


def start_net_pair(limit, size=7):
    now = FakeTime()
    host = Side(now)
    guest = Side(now)
    first, second = socket.socketpair()
    host.controller.start_network_game(size, Connection(first), True, limit)
    guest.controller.start_network_game(size, Connection(second), False, limit)
    return host, guest, now


def test_network_clocks_start_together():
    host, guest, now = start_net_pair(120)
    assert host.recorder.last_data()["clock"]["running"] == "red"
    assert guest.recorder.last_data()["clock"]["running"] == "red"
    assert guest.recorder.last_data()["clock"]["red"] == 120


def test_network_clock_follows_moves():
    host, guest, now = start_net_pair(120)
    now.pass_seconds(10)
    host.controller.cell_clicked(1, 1)
    assert wait_until([host, guest], lambda: guest.recorder.last_data()["clock"]["running"] == "blue")
    assert guest.recorder.last_data()["clock"]["red"] == 110
    assert host.recorder.last_data()["clock"]["red"] == 110


def test_network_timeout_is_decided_by_its_owner():
    host, guest, now = start_net_pair(60)
    now.pass_seconds(61)  # у червоних (хоста) вийшов час
    # Гість бачить 0 у своїй копії годинника, але програш не оголошує сам.
    guest.controller.poll()
    assert guest.recorder.last_data()["winner"] is None
    # Хост оголошує свою поразку і повідомляє суперника.
    host.controller.poll()
    assert host.recorder.last_data()["winner"] == "blue"
    assert host.recorder.last_data()["reason"] == "timeout"
    assert wait_until([host, guest], lambda: guest.recorder.last_data()["winner"] == "blue")
    assert guest.recorder.last_data()["reason"] == "timeout"
    assert guest.controller.cell_clicked(3, 3) is False
    assert guest.controller.undo() is False


def test_network_guest_timeout():
    host, guest, now = start_net_pair(60)
    host.controller.cell_clicked(1, 1)
    wait_until([host, guest], lambda: len(guest.engine.stones) == 1)
    now.pass_seconds(61)  # тепер іде час гостя (сині)
    host.controller.poll()
    assert host.recorder.last_data()["winner"] is None
    guest.controller.poll()
    assert guest.recorder.last_data()["winner"] == "red"
    assert wait_until([host, guest], lambda: host.recorder.last_data()["winner"] == "red")
    assert host.recorder.last_data()["reason"] == "timeout"


def test_timeout_message_without_clock_is_a_violation():
    now = FakeTime()
    host = Side(now)
    first, second = socket.socketpair()
    host.controller.start_network_game(7, Connection(first), True)
    raw = Connection(second)
    raw.send(NetMessage(TIMEOUT))
    assert wait_until([host], lambda: host.recorder.last().kind() == "error")
    assert "timeout" in host.recorder.last_data()["message"].lower()
    assert host.recorder.last_data()["connected"] is False


def test_network_game_cannot_be_saved_with_clock():
    host, guest, now = start_net_pair(60)
    with pytest.raises(RuntimeError):
        host.controller.export_game()


def test_network_game_with_a_clock_only_in_human_mode():
    # Режими host і join дозволяють годинник, а поганий ліміт відхиляється.
    now = FakeTime()
    side = Side(now)
    first, second = socket.socketpair()
    connection = Connection(first)
    with pytest.raises(ValueError):
        side.controller.start_network_game(7, connection, True, -5)
    assert connection.is_closed() is True
    second.close()


def wait_for(condition, seconds=3.0):
    end = time.time() + seconds
    while time.time() < end:
        if condition():
            return True
        time.sleep(0.01)
    return condition()


def test_lobby_passes_the_time_limit():
    host = HostLobby(0, 9, 90)
    join = JoinLobby("127.0.0.1", host.port())
    assert wait_for(lambda: host.is_ready() and join.is_ready())
    assert host.seconds() == 90
    assert join.seconds() == 90
    assert join.size() == 9
    host.cancel()
    join.cancel()


def test_lobby_without_time_limit():
    host = HostLobby(0, 7)
    join = JoinLobby("127.0.0.1", host.port())
    assert wait_for(lambda: host.is_ready() and join.is_ready())
    assert host.seconds() == 0
    assert join.seconds() == 0
    host.cancel()
    join.cancel()

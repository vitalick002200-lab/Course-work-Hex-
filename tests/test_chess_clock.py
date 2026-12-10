import pytest

from core.chess_clock import ChessClock


class FakeTime:
    # Підставний час: рухається лише коли тест каже.
    def __init__(self):
        self.value = 100.0

    def __call__(self):
        return self.value

    def pass_seconds(self, seconds):
        self.value = self.value + seconds


def test_bad_limit():
    with pytest.raises(ValueError):
        ChessClock(0)
    with pytest.raises(ValueError):
        ChessClock(-5)


def test_new_clock_is_stopped():
    clock = ChessClock(300, FakeTime())
    assert clock.limit() == 300
    assert clock.running() is None
    assert clock.remaining("red") == 300
    assert clock.remaining("blue") == 300
    assert clock.expired() is None


def test_only_running_player_loses_time():
    now = FakeTime()
    clock = ChessClock(300, now)
    clock.start("red")
    now.pass_seconds(40)
    assert clock.running() == "red"
    assert clock.remaining("red") == 260
    assert clock.remaining("blue") == 300


def test_switching_players():
    now = FakeTime()
    clock = ChessClock(300, now)
    clock.start("red")
    now.pass_seconds(40)
    clock.start("blue")
    now.pass_seconds(10)
    clock.start("red")
    now.pass_seconds(5)
    assert clock.remaining("red") == 255
    assert clock.remaining("blue") == 290


def test_stop_keeps_time():
    now = FakeTime()
    clock = ChessClock(300, now)
    clock.start("blue")
    now.pass_seconds(30)
    clock.stop()
    now.pass_seconds(1000)
    assert clock.running() is None
    assert clock.remaining("blue") == 270
    assert clock.expired() is None


def test_expired():
    now = FakeTime()
    clock = ChessClock(60, now)
    clock.start("red")
    now.pass_seconds(59)
    assert clock.expired() is None
    now.pass_seconds(1)
    assert clock.expired() == "red"
    now.pass_seconds(100)
    assert clock.remaining("red") == 0
    clock.stop()
    assert clock.remaining("red") == 0


def test_set_remaining():
    now = FakeTime()
    clock = ChessClock(300, now)
    clock.start("red")
    clock.set_remaining(12.5, 200)
    assert clock.running() is None
    assert clock.remaining("red") == 12.5
    assert clock.remaining("blue") == 200

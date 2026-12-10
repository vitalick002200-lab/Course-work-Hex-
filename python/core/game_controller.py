import math

from ai.player_factory import PlayerFactory
from commands.command_history import CommandHistory
from commands.place_stone_command import PlaceStoneCommand
from commands.swap_command import SwapCommand
from core.chess_clock import ChessClock
from core.game_event import GameEvent
from net.net_message import ANSWER, MOVE, REQUEST, SWAP, TIMEOUT, NetMessage
from persistence.saved_game import MoveRecord, SavedGame

MODES = {
    "hvh": ("human", "human"),
    "hvc": ("human", "ai"),
    "chv": ("ai", "human"),
    "host": ("human", "remote"),
    "join": ("remote", "human"),
}
NET_MODES = ["host", "join"]
CLOCK_MODES = ["hvh", "host", "join"]


class GameController:
    def __init__(self, engine, factory=None, now=None):
        self._engine = engine
        if factory is None:
            factory = PlayerFactory()
        self._factory = factory
        self._history = CommandHistory()
        self._players = {}
        self._observers = []
        self._started = False
        self._worker = None
        self._mode = "hvh"
        self._level = "easy"
        self._connection = None
        self._pending = None   # запит, який ми надіслали суперникові і чекаємо відповіді
        self._incoming = None  # запит суперника, на який ще немає відповіді
        self._now = now        # функція часу для годинника (None = справжній час)
        self._clock = None
        self._time_loser = None  # колір гравця, у якого вийшов час
        self._paused = False     # завантажену партію ще не підтвердили, годинник стоїть
        self._last_shown = None  # остання показана секунда (щоб не розсилати зайві tick)

    def engine(self):
        return self._engine

    def ai_started(self, worker):
        self._worker = worker
        self._notify(self._make_event("changed"))

    def is_thinking(self):
        return self._worker is not None

    def subscribe(self, observer):
        self._observers.append(observer)

    def start_game(self, size, mode, level="easy", time_limit=0):
        if mode in NET_MODES:
            raise ValueError("Use start_network_game for network modes")
        self._begin(size, mode, level, time_limit)
        self._close_connection()
        self._sync_clock()
        self._notify(self._make_event("started"))
        self._next_turn()

    def start_network_game(self, size, connection, is_host, time_limit=0):
        mode = "join"
        if is_host:
            mode = "host"
        try:
            self._begin(size, mode, "easy", time_limit)
        except (ValueError, RuntimeError):
            connection.close()
            raise
        self._close_connection()
        self._connection = connection
        self._sync_clock()
        self._notify(self._make_event("started"))

    def is_paused(self):
        return self._paused

    def resume_clock(self):
        if not self._paused:
            return False
        self._paused = False
        self._sync_clock()
        self._notify(self._make_event("changed"))
        return True

    def incoming_request(self):
        return self._incoming

    def answer_request(self, accepted):
        if self._incoming is None:
            return False
        action = self._incoming
        self._incoming = None
        self._send(NetMessage(ANSWER, accepted=accepted))
        if accepted:
            self._apply_action(action)
        self._notify(self._make_event("changed"))
        return True

    def export_game(self):
        if not self._started:
            raise RuntimeError("No game to save")
        if self._is_network():
            raise RuntimeError("A network game can't be saved")
        if self.is_thinking():
            raise RuntimeError("AI is thinking")
        moves = []
        for command in self._history.commands():
            kind, row, col = command.describe()
            moves.append(MoveRecord(kind, row, col))
        saved_game = SavedGame(self._engine.size(), self._mode, self._level, moves)
        if self._clock is not None:
            saved_game.time_limit = self._clock.limit()
            saved_game.red_left = self._clock.remaining("red")
            saved_game.blue_left = self._clock.remaining("blue")
        return saved_game

    def load_game(self, saved_game):
        if self.is_thinking():
            raise RuntimeError("AI is thinking")
        if self._is_network():
            raise RuntimeError("Start a new game to leave the network game first")
        old_game = None
        if self._started:
            old_game = self.export_game()
        try:
            self._replay(saved_game)
        except (ValueError, RuntimeError):
            if old_game is not None:
                self._replay(old_game)
                self._paused = False
                self._sync_clock()
            else:
                self._started = False
            raise
        self._notify(self._make_event("started"))
        self._next_turn()

    def cell_clicked(self, row, col):
        if not self._can_act():
            return False
        if not self._human_to_move():
            return False
        try:
            self._history.run(PlaceStoneCommand(self._engine, row, col))
        except (ValueError, RuntimeError) as error:
            self._notify(self._make_event("error", str(error)))
            return False
        self._send(NetMessage(MOVE, row=row, col=col))
        self._sync_clock()
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def request_swap(self):
        if not self._can_act():
            return False
        if not self._human_to_move():
            return False
        if not self._engine.can_swap():
            self._notify(self._make_event("error", "Swap is not allowed now"))
            return False
        self._history.run(SwapCommand(self._engine))
        self._send(NetMessage(SWAP))
        self._sync_clock()
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def undo(self):
        if self._is_network():
            return self._ask_opponent("undo")
        self._check_timeout()
        if not self._started or self.is_thinking() or self._clock_blocks():
            return False
        if not self._history.can_undo():
            return False
        self._history.undo()
        while self._history.can_undo() and not self._human_to_move():
            self._history.undo()
        self._sync_clock()
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def redo(self):
        if self._is_network():
            return self._ask_opponent("redo")
        self._check_timeout()
        if not self._started or self.is_thinking() or self._clock_blocks():
            return False
        if not self._history.can_redo():
            return False
        self._history.redo()
        while self._history.can_redo() and not self._human_to_move():
            self._history.redo()
        self._sync_clock()
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def poll(self):
        changed = self._poll_network()
        if self._poll_ai():
            changed = True
        if self._poll_clock():
            changed = True
        return changed

    def _poll_ai(self):
        if self._worker is None or not self._worker.is_done():
            return False
        worker = self._worker
        self._worker = None

        if worker.error() is not None:
            self._notify(self._make_event("error", "AI error: " + str(worker.error())))
            return True
        try:
            if worker.wants_swap():
                self._history.run(SwapCommand(self._engine))
            else:
                row, col = worker.move()
                self._history.run(PlaceStoneCommand(self._engine, row, col))
        except (ValueError, RuntimeError) as error:
            self._notify(self._make_event("error", "AI error: " + str(error)))
            return True
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def wait_for_ai(self):
        if self._worker is None:
            return False
        self._worker.join()
        return self.poll()

    def _begin(self, size, mode, level, time_limit=0):
        if mode not in MODES:
            raise ValueError("Unknown mode: " + str(mode))
        if self.is_thinking():
            raise RuntimeError("AI is thinking")
        if time_limit < 0:
            raise ValueError("Time limit can't be negative")
        if time_limit > 0 and mode not in CLOCK_MODES:
            raise ValueError("The clock is available only in human vs human games")

        red_kind, blue_kind = MODES[mode]
        red = self._factory.create(red_kind, "red", level)
        blue = self._factory.create(blue_kind, "blue", level)

        self._engine.new_game(size)
        self._players = {"red": red, "blue": blue}
        self._history.clear()
        self._started = True
        self._mode = mode
        self._level = level
        self._pending = None
        self._incoming = None
        self._clock = None
        if time_limit > 0:
            self._clock = ChessClock(time_limit, self._now)
        self._time_loser = None
        self._paused = False
        self._last_shown = None

    def _replay(self, saved_game):
        if saved_game.mode in NET_MODES:
            raise ValueError("A network game can't be loaded")
        limit = saved_game.time_limit
        if limit is None:
            limit = 0
        if limit > 0:
            self._check_saved_clock(saved_game, limit)
        self._begin(saved_game.size, saved_game.mode, saved_game.level, limit)
        for record in saved_game.moves:
            if record.kind == "place":
                if record.row is None or record.col is None:
                    raise ValueError("Move record without coordinates")
                self._history.run(PlaceStoneCommand(self._engine, record.row, record.col))
            elif record.kind == "swap":
                self._history.run(SwapCommand(self._engine))
            else:
                raise ValueError("Unknown move kind: " + str(record.kind))
        if limit > 0:
            self._clock.set_remaining(saved_game.red_left, saved_game.blue_left)
            if self._engine.winner() is None:
                if saved_game.red_left <= 0:
                    self._time_loser = "red"
                elif saved_game.blue_left <= 0:
                    self._time_loser = "blue"
                else:
                    self._paused = True

    def _check_saved_clock(self, saved_game, limit):
        if saved_game.mode not in CLOCK_MODES:
            raise ValueError("The clock is available only in human vs human games")
        for left in [saved_game.red_left, saved_game.blue_left]:
            if left is None or left < 0 or left > limit:
                raise ValueError("Bad remaining time in the saved game")


    def _my_color(self):
        if self._mode == "host":
            return "red"
        if self._mode == "join":
            return "blue"
        return None

    def _winner(self):
        if self._time_loser is not None:
            if self._time_loser == "red":
                return "blue"
            return "red"
        return self._engine.winner()

    def _clock_blocks(self):
        return self._time_loser is not None or self._paused

    def _sync_clock(self):
        if self._clock is None or self._paused:
            return
        if self._winner() is not None:
            self._clock.stop()
        else:
            self._clock.start(self._engine.current_player())
        self._last_shown = None

    def _check_timeout(self):
        if self._clock is None or self._paused or self._time_loser is not None:
            return False
        color = self._clock.expired()
        if color is None:
            return False
        if self._is_network() and color != self._my_color():
            return False
        self._time_loser = color
        self._clock.stop()
        if self._is_network():
            self._send(NetMessage(TIMEOUT))
        self._notify(self._make_event("changed"))
        return True

    def _poll_clock(self):
        if self._clock is None or self._clock.running() is None:
            return False
        if self._check_timeout():
            return True
        shown = math.ceil(self._clock.remaining(self._clock.running()))
        if shown == self._last_shown:
            return False
        self._last_shown = shown
        self._notify(self._make_event("tick"))
        return True

    def _remote_timeout(self):
        if self._clock is None or self._time_loser is not None or self._my_color() is None:
            self._connection_failed("Unexpected timeout message from the opponent")
            return
        if self._my_color() == "red":
            self._time_loser = "blue"
        else:
            self._time_loser = "red"
        self._clock.stop()
        self._notify(self._make_event("changed"))

    def _is_network(self):
        return self._started and self._mode in NET_MODES

    def _send(self, message):
        if self._connection is not None:
            self._connection.send(message)

    def _close_connection(self):
        if self._connection is not None:
            self._connection.close()
        self._connection = None
        self._pending = None
        self._incoming = None

    def _connection_failed(self, text):
        self._close_connection()
        self._notify(self._make_event("error", text))

    def _ask_opponent(self, action):
        self._check_timeout()
        if self._connection is None or self._pending is not None or self._incoming is not None:
            return False
        if self._clock_blocks():
            return False
        if not self._can_apply(action):
            return False
        self._pending = action
        self._send(NetMessage(REQUEST, action=action))
        self._notify(self._make_event("changed"))
        return True

    def _can_apply(self, action):
        if action == "undo":
            return self._history.can_undo()
        if action == "redo":
            return self._history.can_redo()
        return False

    def _apply_action(self, action):
        if not self._can_apply(action):
            self._connection_failed("Games are out of sync")
            return
        if action == "undo":
            self._history.undo()
        else:
            self._history.redo()
        self._sync_clock()

    def _poll_network(self):
        if self._connection is None:
            return False
        closed = self._connection.is_closed()
        reason = self._connection.reason()
        changed = False
        while self._connection is not None:
            message = self._connection.receive()
            if message is None:
                break
            self._handle_message(message)
            changed = True
        if closed and self._connection is not None:
            self._connection_failed("Connection lost: " + reason)
            changed = True
        return changed

    def _remote_to_move(self):
        if not self._started or self._winner() is not None:
            return False
        return self._players[self._engine.current_player()].is_remote()

    def _handle_message(self, message):
        if message.kind == MOVE:
            self._remote_move(message)
        elif message.kind == SWAP:
            self._remote_swap()
        elif message.kind == REQUEST:
            self._remote_request(message)
        elif message.kind == ANSWER:
            self._remote_answer(message)
        elif message.kind == TIMEOUT:
            self._remote_timeout()

    def _remote_move(self, message):
        if not self._remote_to_move() or message.row is None or message.col is None:
            self._connection_failed("Unexpected move from the opponent")
            return
        try:
            self._history.run(PlaceStoneCommand(self._engine, message.row, message.col))
        except (ValueError, RuntimeError) as error:
            self._connection_failed("Bad move from the opponent: " + str(error))
            return
        self._sync_clock()
        self._notify(self._make_event("changed"))

    def _remote_swap(self):
        if not self._remote_to_move() or not self._engine.can_swap():
            self._connection_failed("Unexpected swap from the opponent")
            return
        self._history.run(SwapCommand(self._engine))
        self._sync_clock()
        self._notify(self._make_event("changed"))

    def _remote_request(self, message):
        action = message.action
        if action != "undo" and action != "redo":
            self._connection_failed("Unknown request from the opponent")
            return
        if self._pending is not None or self._incoming is not None or not self._can_apply(action):
            self._send(NetMessage(ANSWER, accepted=False))
            return
        self._incoming = action
        self._notify(self._make_event("changed"))

    def _remote_answer(self, message):
        if self._pending is None:
            return
        action = self._pending
        self._pending = None
        if message.accepted is True:
            self._apply_action(action)
            self._notify(self._make_event("changed"))
        else:
            self._notify(self._make_event("error", "The opponent declined the request"))

    def _blocked(self):
        if self.is_thinking() or self._clock_blocks():
            return True
        if self._is_network():
            if self._connection is None or self._pending is not None or self._incoming is not None:
                return True
        return False

    def _can_act(self):
        self._check_timeout()
        if not self._started or self._blocked():
            return False
        if self._winner() is not None:
            return False
        return True

    def _human_to_move(self):
        player = self._players[self._engine.current_player()]
        return player.accepts_ui_input()

    def _next_turn(self):
        if self._winner() is not None:
            return
        player = self._players[self._engine.current_player()]
        player.take_turn(self)

    def _notify(self, event):
        for observer in self._observers:
            observer.on_game_changed(event)

    def _make_event(self, kind, message=None):
        engine = self._engine
        size = engine.size()
        cells = []
        for row in range(size):
            line = []
            for col in range(size):
                line.append(engine.cell(row, col))
            cells.append(line)

        thinking = self.is_thinking()
        blocked = self._blocked()
        you = None
        if self._mode == "host":
            you = "red"
        elif self._mode == "join":
            you = "blue"
        data = {
            "size": size,
            "cells": cells,
            "current": engine.current_player(),
            "winner": self._winner(),
            "path": engine.winning_path(),
            "can_swap": engine.can_swap() and not blocked and self._human_to_move(),
            "can_undo": self._history.can_undo() and not blocked,
            "can_redo": self._history.can_redo() and not blocked,
            "thinking": thinking,
            "network": self._is_network(),
            "connected": self._connection is not None,
            "waiting": self._pending is not None,
            "request": self._incoming,
            "you": you,
            "clock": self._clock_data(),
            "paused": self._paused,
            "reason": None,
        }
        if self._time_loser is not None:
            data["reason"] = "timeout"
        if message is not None:
            data["message"] = message
        return GameEvent(kind, data)

    def _clock_data(self):
        if self._clock is None:
            return None
        return {"red": self._clock.remaining("red"),
                "blue": self._clock.remaining("blue"),
                "running": self._clock.running()}

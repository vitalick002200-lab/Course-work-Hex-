from ai.player_factory import PlayerFactory
from commands.command_history import CommandHistory
from commands.place_stone_command import PlaceStoneCommand
from commands.swap_command import SwapCommand
from core.game_event import GameEvent
from net.net_message import ANSWER, MOVE, REQUEST, SWAP, NetMessage
from persistence.saved_game import MoveRecord, SavedGame

#  хто грає червоними (ходять першими) і хто синіми
MODES = {
    "hvh": ("human", "human"),
    "hvc": ("human", "ai"),
    "chv": ("ai", "human"),
    # хост грає червоними гість синіми, суперник це "remote".
    "host": ("human", "remote"),
    "join": ("remote", "human"),
}
NET_MODES = ["host", "join"]


class GameController:
    # приймає дії від інтерфейсу виконує їх через історію команд
    # запускає ші і розсилає спостерігачам GameEvent
    # все працює в потоці інтерфейсу єдиний інший потік це AIWorker а його результат
    # забирає метод poll який інтерфейс має викликати по таймеру (кожні 50 мс)
    # Поки ШІ думає, кліки, обмін, скасування, повтор і нова партія відхиляються
    # ходи суперника приходять з Connection, їх теж забирає poll
    # cкасування і повтор у мережі потребують згоди суперника (запит і відповідь)

    def __init__(self, engine, factory=None):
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
        self._pending = None   # запит який надіслали суперникові і чекаємо відповіді
        self._incoming = None  # запит суперника на який ще немає відповіді

    def engine(self):
        return self._engine

    def ai_started(self, worker):
        self._worker = worker
        self._notify(self._make_event("changed"))

    def is_thinking(self):
        return self._worker is not None

    def subscribe(self, observer):
        self._observers.append(observer)

    def start_game(self, size, mode, level="easy"):
        if mode in NET_MODES:
            raise ValueError("Use start_network_game for network modes")
        self._begin(size, mode, level)
        self._close_connection()
        self._notify(self._make_event("started"))
        self._next_turn()

    def start_network_game(self, size, connection, is_host):
        mode = "join"
        if is_host:
            mode = "host"
        try:
            self._begin(size, mode, "easy")
        except (ValueError, RuntimeError):
            connection.close()
            raise
        self._close_connection()
        self._connection = connection
        self._notify(self._make_event("started"))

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
        return SavedGame(self._engine.size(), self._mode, self._level, moves)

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
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def undo(self):
        if self._is_network():
            return self._ask_opponent("undo")
        if not self._started or self.is_thinking():
            return False
        if not self._history.can_undo():
            return False
        self._history.undo()
        while self._history.can_undo() and not self._human_to_move():
            self._history.undo()
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def redo(self):
        if self._is_network():
            return self._ask_opponent("redo")
        if not self._started or self.is_thinking():
            return False
        if not self._history.can_redo():
            return False
        self._history.redo()
        while self._history.can_redo() and not self._human_to_move():
            self._history.redo()
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def poll(self):
        changed = self._poll_network()
        if self._poll_ai():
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

    def _begin(self, size, mode, level):
        if mode not in MODES:
            raise ValueError("Unknown mode: " + str(mode))
        if self.is_thinking():
            raise RuntimeError("AI is thinking")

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

    def _replay(self, saved_game):
        if saved_game.mode in NET_MODES:
            raise ValueError("A network game can't be loaded")
        self._begin(saved_game.size, saved_game.mode, saved_game.level)
        for record in saved_game.moves:
            if record.kind == "place":
                if record.row is None or record.col is None:
                    raise ValueError("Move record without coordinates")
                self._history.run(PlaceStoneCommand(self._engine, record.row, record.col))
            elif record.kind == "swap":
                self._history.run(SwapCommand(self._engine))
            else:
                raise ValueError("Unknown move kind: " + str(record.kind))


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
        if self._connection is None or self._pending is not None or self._incoming is not None:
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
        if not self._started or self._engine.winner() is not None:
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

    def _remote_move(self, message):
        if not self._remote_to_move() or message.row is None or message.col is None:
            self._connection_failed("Unexpected move from the opponent")
            return
        try:
            self._history.run(PlaceStoneCommand(self._engine, message.row, message.col))
        except (ValueError, RuntimeError) as error:
            self._connection_failed("Bad move from the opponent: " + str(error))
            return
        self._notify(self._make_event("changed"))

    def _remote_swap(self):
        if not self._remote_to_move() or not self._engine.can_swap():
            self._connection_failed("Unexpected swap from the opponent")
            return
        self._history.run(SwapCommand(self._engine))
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
        if self.is_thinking():
            return True
        if self._is_network():
            if self._connection is None or self._pending is not None or self._incoming is not None:
                return True
        return False

    def _can_act(self):
        if not self._started or self._blocked():
            return False
        if self._engine.winner() is not None:
            return False
        return True

    def _human_to_move(self):
        player = self._players[self._engine.current_player()]
        return player.accepts_ui_input()

    def _next_turn(self):
        if self._engine.winner() is not None:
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
            "winner": engine.winner(),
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
        }
        if message is not None:
            data["message"] = message
        return GameEvent(kind, data)

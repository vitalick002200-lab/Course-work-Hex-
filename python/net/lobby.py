import os
import socket
import threading

from mapper.object_mapper import ObjectMapper
from net.connection import Connection
from net.net_message import START, NetMessage


def local_address():
    # IP цього комп'ютера в локальній мережі
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("8.8.8.8", 80))
        return probe.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        probe.close()


class Lobby:
    # встановлення з'єднання до початку партії, робота йде в окремому потоці
    # інтерфейс питає is_ready і error по таймеру коли все ж готове, то connection()
    # і size дають результат який потім передається в GameController.start_network_game()

    def __init__(self, mapper):
        self._mapper = mapper
        self._connection = None
        self._size = None
        self._seconds = 0
        self._error = None
        self._cancelled = False
        self._thread = None

    def is_host(self):
        raise NotImplementedError()

    def is_ready(self):
        raise NotImplementedError()

    def error(self):
        return self._error

    def connection(self):
        return self._connection

    def size(self):
        return self._size

    def seconds(self):
        return self._seconds

    def cancel(self):
        self._cancelled = True
        if self._connection is not None:
            self._connection.close()

    def _start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        raise NotImplementedError()


class HostLobby(Lobby):
    def __init__(self, port, size, seconds=0, mapper=None):
        if mapper is None:
            mapper = ObjectMapper()
        Lobby.__init__(self, mapper)
        self._board_size = size
        self._board_seconds = seconds
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            if os.name != "nt":
                self._server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._server.bind(("", port))
            self._server.listen(1)
        except OSError:
            self._server.close()
            raise
        self._port = self._server.getsockname()[1]
        self._server.settimeout(0.2)
        self._start()

    def port(self):
        return self._port

    def is_host(self):
        return True

    def is_ready(self):
        return self._connection is not None and self._size is not None

    def _run(self):
        client = None
        while not self._cancelled and client is None:
            try:
                client, address = self._server.accept()
            except socket.timeout:
                pass
            except OSError as error:
                self._error = "Listen failed: " + str(error)
                break
        self._server.close()
        if client is None:
            return
        if self._cancelled:
            client.close()
            return
        client.settimeout(None)
        connection = Connection(client, self._mapper)
        connection.send(NetMessage(START, size=self._board_size, seconds=self._board_seconds))
        self._size = self._board_size
        self._seconds = self._board_seconds
        self._connection = connection


class JoinLobby(Lobby):
    def __init__(self, host, port, mapper=None):
        if mapper is None:
            mapper = ObjectMapper()
        Lobby.__init__(self, mapper)
        self._host = host
        self._port = port
        self._start()

    def is_host(self):
        return False

    def is_ready(self):
        if self._connection is None or self._error is not None:
            return False
        if self._size is not None:
            return True
        message = self._connection.receive()
        if message is not None:
            if message.kind == START and message.size is not None:
                self._size = message.size
                if message.seconds is not None:
                    self._seconds = message.seconds
                return True
            self._error = "Unexpected first message from host"
            self._connection.close()
        elif self._connection.is_closed():
            self._error = self._connection.reason()
        return False

    def _run(self):
        try:
            sock = socket.create_connection((self._host, self._port), timeout=5)
        except OSError as error:
            self._error = "Cannot connect to " + str(self._host) + ":" + str(self._port) + " (" + str(error) + ")"
            return
        if self._cancelled:
            sock.close()
            return
        sock.settimeout(None)
        self._connection = Connection(sock, self._mapper)

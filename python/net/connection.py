import queue
import socket
import threading

from mapper.object_mapper import ObjectMapper
from net.net_message import KINDS, NetMessage


class Connection:
    # зєднання з суперником, повідомлення є рядками JSON
    # окремий потік читає сокет і складає повідомлення в чергу де й інтерфейс забирає їх
    # через метод receive у своєму потоці не блокуючи нічого

    def __init__(self, sock, mapper=None):
        if mapper is None:
            mapper = ObjectMapper()
        self._socket = sock
        self._mapper = mapper
        self._inbox = queue.Queue()
        self._send_lock = threading.Lock()
        self._closed = False
        self._reason = ""
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def send(self, message):
        if self._closed:
            return False
        text = self._mapper.to_json(message, indent=None) + "\n"
        try:
            with self._send_lock:
                self._socket.sendall(text.encode("utf-8"))
        except OSError as error:
            self._finish("Send failed: " + str(error))
            return False
        return True

    def receive(self):
        try:
            return self._inbox.get_nowait()
        except queue.Empty:
            return None

    def is_closed(self):
        return self._closed

    def reason(self):
        return self._reason

    def close(self):
        self._finish("Closed locally")

    def _read_loop(self):
        try:
            with self._socket.makefile("r", encoding="utf-8", newline="\n") as stream:
                for line in stream:
                    line = line.strip()
                    if line == "":
                        continue
                    message = self._mapper.from_json(NetMessage, line)
                    if message.kind not in KINDS:
                        raise ValueError("Unknown message kind: " + str(message.kind))
                    self._inbox.put(message)
            self._finish("Opponent disconnected")
        except (OSError, ValueError) as error:
            self._finish("Connection error: " + str(error))

    def _finish(self, reason):
        if self._closed:
            return
        self._reason = reason
        self._closed = True
        try:
            self._socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self._socket.close()
        except OSError:
            pass
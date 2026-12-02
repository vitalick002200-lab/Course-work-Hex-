import socket
import time

import pytest

from mapper.object_mapper import ObjectMapper
from net.connection import Connection
from net.lobby import HostLobby, JoinLobby, local_address
from net.net_message import ANSWER, MOVE, REQUEST, START, SWAP, NetMessage


def wait_for(condition, seconds=3.0):
    end = time.time() + seconds
    while time.time() < end:
        if condition():
            return True
        time.sleep(0.01)
    return condition()


def receive_one(connection):
    box = []

    def got():
        message = connection.receive()
        if message is not None:
            box.append(message)
        return len(box) > 0

    assert wait_for(got)
    return box[0]


def connected_pair():
    first, second = socket.socketpair()
    return Connection(first), Connection(second)


def test_message_round_trip():
    mapper = ObjectMapper()
    text = mapper.to_json(NetMessage(MOVE, row=2, col=5), indent=None)
    assert "\n" not in text
    message = mapper.from_json(NetMessage, text)
    assert message.kind == MOVE
    assert message.row == 2
    assert message.col == 5
    assert message.size is None
    assert message.accepted is None


def test_message_fields():
    mapper = ObjectMapper()
    message = mapper.from_json(NetMessage, mapper.to_json(NetMessage(ANSWER, accepted=False), indent=None))
    assert message.accepted is False
    message = mapper.from_json(NetMessage, mapper.to_json(NetMessage(REQUEST, action="undo"), indent=None))
    assert message.action == "undo"


def test_send_and_receive():
    a, b = connected_pair()
    assert a.send(NetMessage(MOVE, row=1, col=2)) is True
    assert a.send(NetMessage(SWAP)) is True
    first = receive_one(b)
    second = receive_one(b)
    assert (first.kind, first.row, first.col) == (MOVE, 1, 2)
    assert second.kind == SWAP
    assert b.receive() is None
    a.close()
    b.close()


def test_both_directions():
    a, b = connected_pair()
    a.send(NetMessage(MOVE, row=0, col=0))
    b.send(NetMessage(MOVE, row=3, col=3))
    assert receive_one(b).row == 0
    assert receive_one(a).row == 3
    a.close()
    b.close()


def test_close_is_noticed_by_the_other_side():
    a, b = connected_pair()
    a.send(NetMessage(SWAP))
    a.close()
    assert wait_for(b.is_closed)
    assert receive_one(b).kind == SWAP
    assert "disconnected" in b.reason()
    assert b.send(NetMessage(SWAP)) is False


def test_local_close():
    a, b = connected_pair()
    a.close()
    assert a.is_closed() is True
    assert a.reason() == "Closed locally"
    assert a.send(NetMessage(SWAP)) is False
    a.close()
    b.close()


def test_bad_line_closes_connection():
    first, second = socket.socketpair()
    connection = Connection(second)
    first.sendall(b"this is not json\n")
    assert wait_for(connection.is_closed)
    assert "error" in connection.reason().lower()
    first.close()


def test_unknown_kind_closes_connection():
    first, second = socket.socketpair()
    connection = Connection(second)
    first.sendall(b'{"kind": "hack"}\n')
    assert wait_for(connection.is_closed)
    first.close()


def test_wrong_field_type_closes_connection():
    first, second = socket.socketpair()
    connection = Connection(second)
    first.sendall(b'{"kind": "move", "row": "x", "col": 1}\n')
    assert wait_for(connection.is_closed)
    first.close()


def test_host_and_join():
    host = HostLobby(0, 9)
    join = JoinLobby("127.0.0.1", host.port())
    assert wait_for(lambda: host.is_ready() and join.is_ready())
    assert host.is_host() is True
    assert join.is_host() is False
    assert host.size() == 9
    assert join.size() == 9
    assert host.error() is None
    assert join.error() is None

    host.connection().send(NetMessage(MOVE, row=0, col=0))
    assert receive_one(join.connection()).kind == MOVE
    join.connection().send(NetMessage(SWAP))
    assert receive_one(host.connection()).kind == SWAP
    host.cancel()
    join.cancel()


def test_join_without_host():
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()

    join = JoinLobby("127.0.0.1", port)
    assert wait_for(lambda: join.error() is not None)
    assert join.is_ready() is False
    assert "Cannot connect" in join.error()


def test_host_port_in_use():
    first = HostLobby(0, 7)
    with pytest.raises(OSError):
        HostLobby(first.port(), 7)
    first.cancel()


def test_host_cancel():
    host = HostLobby(0, 7)
    host.cancel()
    assert host.is_ready() is False
    assert wait_for(lambda: can_bind(host.port()))


def can_bind(port):
    probe = socket.socket()
    try:
        probe.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        probe.close()


def test_join_bad_first_message():
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    join = JoinLobby("127.0.0.1", server.getsockname()[1])
    client, address = server.accept()
    client.sendall(b'{"kind": "move", "row": 1, "col": 1}\n')
    assert wait_for(lambda: join.is_ready() or join.error() is not None)
    assert join.is_ready() is False
    assert join.error() is not None
    client.close()
    server.close()


def test_local_address():
    address = local_address()
    assert len(address.split(".")) == 4

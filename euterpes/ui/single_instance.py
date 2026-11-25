"""One window at a time: a second launch hands its file to the running window and quits.

Opening a ``.ly`` file from the file manager while Euterpes runs used to start a second
program with its own sound card stream. Now the first program listens on a local socket, named
per user, and a later launch sends it a short JSON message instead: the file to open, if any,
and the desktop's activation token, which Wayland needs before it lets a window come forward.
"""

from __future__ import annotations

import getpass
import hashlib
import json
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from PySide6.QtCore import QByteArray, QObject
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from shiboken6 import isValid

from euterpes import APP_NAME
from euterpes.paths import runtime_dir

MAX_MESSAGE = 8192
"""The most bytes read from one message: a path and a token, never more."""
RECEIVED = b"ok"
"""The running window's answer once it has the whole message."""

Message = dict[str, Any]


def server_name() -> str:
    """The socket's name: per user, so two accounts never talk to each other.

    On Linux it is a path in the user's private runtime folder rather than the shared ``/tmp``,
    where another account could take the name first.
    """
    user = hashlib.sha256(getpass.getuser().encode("utf-8")).hexdigest()[:16]
    name = f"{APP_NAME}-{user}"
    if sys.platform.startswith("linux") and os.environ.get("XDG_RUNTIME_DIR"):
        folder = runtime_dir()
        try:
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        except OSError:
            return name
        return str(folder / name)
    return name


def message_from_args(args: Sequence[str]) -> Message:
    """What a launch asks of the running window: a file to open (absolute), or to come forward."""
    message: Message = {"activate": True}
    path = next((arg for arg in args if not arg.startswith("-")), None)
    if path:
        message["open"] = str(Path(path).absolute())
    token = os.environ.get("XDG_ACTIVATION_TOKEN", "")
    if valid_token(token):
        message["activation_token"] = token
    return message


def valid_token(token: object) -> bool:
    """Whether a Wayland activation token looks like one: short printable text."""
    return isinstance(token, str) and 0 < len(token) <= 512 and token.isprintable()


def send_to_running(message: Message, name: str | None = None, wait: int = 400) -> bool:
    """Give the message to a running Euterpes. Returns False if none answers.

    It waits for the window to say it has the message before hanging up: on Windows, bytes not
    yet read when the sender's end closes are lost, and a busy window may read late.
    """
    socket = QLocalSocket()
    socket.connectToServer(name or server_name())
    if not socket.waitForConnected(wait):
        return False
    socket.write(QByteArray(json.dumps(message).encode("utf-8")))
    socket.flush()
    socket.waitForBytesWritten(1000)
    socket.waitForReadyRead(5000)  # the window's answer
    socket.disconnectFromServer()
    if socket.state() != QLocalSocket.LocalSocketState.UnconnectedState:
        socket.waitForDisconnected(1000)
    return True


def listen(
    parent: QObject, handle: Callable[[Message], None], name: str | None = None
) -> QLocalServer:
    """Listen for later launches and hand each message read to ``handle``."""
    name = name or server_name()
    server = QLocalServer(parent)
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)  # this user only
    if not server.listen(name):
        QLocalServer.removeServer(name)  # left behind by a program that crashed
        server.listen(name)

    def connected() -> None:
        socket = server.nextPendingConnection()
        if socket is not None:
            _receive(socket, handle)

    server.newConnection.connect(connected)
    return server


def _receive(socket: QLocalSocket, handle: Callable[[Message], None]) -> None:
    """Read one launch's message as it comes, and hand it on once it is whole."""
    received = bytearray()
    done = False

    def read() -> None:
        nonlocal done
        if done or not isValid(socket):
            return  # handled, or Qt deleted the socket already, as when the program closes
        received.extend(bytes(socket.readAll().data())[: MAX_MESSAGE - len(received)])
        try:
            message = json.loads(bytes(received).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return  # not all here yet, or not a message at all
        done = True
        socket.write(QByteArray(RECEIVED))
        socket.flush()
        if isinstance(message, dict):
            handle(message)

    def closed() -> None:
        read()  # anything left when the launch hung up
        if isValid(socket):
            socket.deleteLater()

    socket.readyRead.connect(read)
    socket.disconnected.connect(closed)
    read()  # what came before the connection was taken

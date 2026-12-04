"""Shared test setup. Every test runs with the network blocked (AC28)."""

import socket

import pytest

from jobs import db

# Loopback stays open: on Windows, Python builds socket.socketpair() (used by asyncio's
# event loop) by connecting to 127.0.0.1. That never leaves the computer.
LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}


class NetworkBlocked(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    """Make any outbound connection or DNS lookup raise, and fail the test if one was tried
    (even if the code under test caught the error)."""
    attempts = []
    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex
    real_getaddrinfo = socket.getaddrinfo

    def refuse_unless_loopback(host):
        if host not in LOOPBACK_HOSTS:
            attempts.append(host)
            raise NetworkBlocked(f"Network call to {host!r} blocked in tests")

    def connect(self, address):
        refuse_unless_loopback(address[0] if isinstance(address, tuple) else address)
        return real_connect(self, address)

    def connect_ex(self, address):
        refuse_unless_loopback(address[0] if isinstance(address, tuple) else address)
        return real_connect_ex(self, address)

    def getaddrinfo(host, *args, **kwargs):
        refuse_unless_loopback(host)
        return real_getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)
    yield attempts
    if attempts:
        pytest.fail(f"Test tried to use the network: {attempts}")


@pytest.fixture
def conn():
    connection = db.connect(":memory:")
    yield connection
    connection.close()

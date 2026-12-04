"""AC28: core runs with no network and without the optional `anthropic` package."""

import importlib
import pkgutil
import socket
import sys

import pytest


def test_outbound_connection_is_blocked(block_network):
    with pytest.raises(RuntimeError, match="blocked"):
        socket.create_connection(("192.0.2.1", 443), timeout=1)  # TEST-NET, never routed
    assert block_network == ["192.0.2.1"]
    block_network.clear()  # the attempt was on purpose; do not fail this test


def test_dns_lookup_is_blocked(block_network):
    with pytest.raises(RuntimeError, match="blocked"):
        socket.getaddrinfo("example.com", 443)
    assert block_network == ["example.com"]
    block_network.clear()


def test_loopback_socket_pair_still_works():
    left, right = socket.socketpair()
    left.sendall(b"ok")
    assert right.recv(2) == b"ok"
    left.close()
    right.close()


def test_jobs_package_imports_without_anthropic(monkeypatch):
    # None in sys.modules makes "import anthropic" raise ImportError.
    monkeypatch.setitem(sys.modules, "anthropic", None)
    # Forget the already-imported jobs modules (monkeypatch puts them back afterwards).
    for name in [n for n in sys.modules if n == "jobs" or n.startswith("jobs.")]:
        monkeypatch.delitem(sys.modules, name)

    jobs = importlib.import_module("jobs")
    names = [info.name for info in pkgutil.walk_packages(jobs.__path__, "jobs.")]
    for name in names:
        importlib.import_module(name)
    assert {"jobs.db", "jobs.status", "jobs.applications", "jobs.followups"} <= set(names)

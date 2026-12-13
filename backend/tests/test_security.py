import os
from pathlib import Path

import pytest

from app.security.permissions import ConfirmationStore, PathPolicy, SecurityError


def test_paths_inside_and_relative(tmp_path):
    root = tmp_path / "safe"
    root.mkdir()
    policy = PathPolicy([root])
    assert policy.resolve("a/b.txt") == root.resolve() / "a" / "b.txt"
    assert policy.resolve(str(root / "x")) == root.resolve() / "x"


@pytest.mark.parametrize("bad", ["../outside.txt", "a/../../outside.txt", "", "   ", "bad\x00name"])
def test_paths_outside_or_invalid_rejected(tmp_path, bad):
    root = tmp_path / "safe"
    root.mkdir()
    with pytest.raises(SecurityError):
        PathPolicy([root]).resolve(bad)


def test_non_string_path_rejected(tmp_path):
    with pytest.raises(SecurityError):
        PathPolicy([tmp_path]).resolve(123)


def test_absolute_outside_rejected(tmp_path):
    root = tmp_path / "safe"
    root.mkdir()
    with pytest.raises(SecurityError):
        PathPolicy([root]).resolve(str(tmp_path / "other.txt"))


@pytest.mark.skipif(os.name == "nt", reason="symlinks need privileges on Windows")
def test_symlink_escape_rejected(tmp_path):
    root, outside = tmp_path / "safe", tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    (outside / "secret.txt").write_text("x")
    (root / "link").symlink_to(outside)
    with pytest.raises(SecurityError):
        PathPolicy([root]).resolve("link/secret.txt")


@pytest.mark.skipif(os.name == "nt", reason="posix system dirs")
def test_forbidden_roots(tmp_path):
    with pytest.raises(SecurityError):
        PathPolicy([Path("/")])
    with pytest.raises(SecurityError):
        PathPolicy([Path("/etc/zimba")])
    with pytest.raises(SecurityError):
        PathPolicy([])


def test_confirmation_single_use_and_expiry():
    now = [0.0]
    store = ConfirmationStore(ttl_seconds=10, clock=lambda: now[0])
    item = store.create("delete_file", {"path": "a"}, "desc")
    assert store.take(item.token).tool == "delete_file"
    with pytest.raises(SecurityError):
        store.take(item.token)  # already used
    item = store.create("delete_file", {}, "d")
    now[0] = 11.0
    with pytest.raises(SecurityError):
        store.take(item.token)  # expired
    with pytest.raises(SecurityError):
        store.take(None)
    with pytest.raises(SecurityError):
        store.take(["x"])


def test_confirmation_capacity():
    store = ConfirmationStore()
    for _ in range(ConfirmationStore.MAX_PENDING):
        store.create("t", {}, "d")
    with pytest.raises(SecurityError):
        store.create("t", {}, "d")

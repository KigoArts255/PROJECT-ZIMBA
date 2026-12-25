from pathlib import Path

import pytest

from app.tools import files as files_mod


def run(manager, tool, **args):
    return manager.execute(tool, args)


def run_ok(manager, tool, **args):
    out = run(manager, tool, **args)
    if out.status == "confirmation_required":
        assert out.voice_confirm is True
        out = manager.confirm(out.confirmation_token, True)
    return out


def test_list_directory_is_read_only_and_lists_entries(manager, safe):
    (safe / "sub").mkdir()
    (safe / "a.txt").write_text("hello")
    out = run(manager, "list_directory", path=".")
    assert out.status == "ok" and out.level == 0
    assert out.data["entries"][0] == "sub" and "a.txt" in out.data["entries"]
    assert "a.txt (5 bytes)" in out.message and "sub\\" in out.message
    assert run(manager, "list_directory").status == "ok"
    assert run(manager, "list_directory", path="missing").status == "failed"


def test_move_asks_first_then_moves(manager, safe):
    (safe / "a.txt").write_text("x")
    out = run(manager, "move_path", source="a.txt", destination="sub/b.txt")
    assert out.status == "confirmation_required" and out.level == 2 and out.voice_confirm is True
    assert out.message.startswith("Sir, can I move ")
    assert (safe / "a.txt").exists()
    done = manager.confirm(out.confirmation_token, True)
    assert done.status == "ok" and not (safe / "a.txt").exists()
    assert (safe / "sub" / "b.txt").read_text() == "x"


def test_move_never_overwrites_or_leaves_safe_folders(manager, safe):
    (safe / "a.txt").write_text("new")
    (safe / "b.txt").write_text("old")
    out = run_ok(manager, "move_path", source="a.txt", destination="b.txt")
    assert out.status == "failed" and "already exists" in out.message
    assert (safe / "b.txt").read_text() == "old" and (safe / "a.txt").exists()

    outside = run(manager, "move_path", source="a.txt", destination=str(safe.parent / "escape.txt"))
    assert outside.status == "denied" and outside.confirmation_token is None

    blocked = run_ok(manager, "move_path", source="a.txt", destination="a.ps1")
    assert blocked.status == "failed" and "won't create" in blocked.message
    assert (safe / "a.txt").exists()


def test_move_folder_into_itself_and_top_level_are_refused(manager, safe):
    (safe / "box").mkdir()
    (safe / "box" / "inner.txt").write_text("x")
    nested = run_ok(manager, "move_path", source="box", destination="box/inner")
    assert nested.status == "failed" and "into itself" in nested.message

    root = run_ok(manager, "move_path", source=".", destination="moved")
    assert root.status == "failed" and "top-level" in root.message


def test_copy_file_and_folder(manager, safe):
    (safe / "a.txt").write_text("data")
    out = run(manager, "copy_path", source="a.txt", destination="copy.txt")
    assert out.status == "confirmation_required" and out.message.startswith("Sir, can I copy ")
    assert manager.confirm(out.confirmation_token, True).status == "ok"
    assert (safe / "copy.txt").read_text() == "data" and (safe / "a.txt").exists()

    (safe / "src").mkdir()
    (safe / "src" / "one.txt").write_text("1")
    assert run_ok(manager, "copy_path", source="src", destination="dst").status == "ok"
    assert (safe / "dst" / "one.txt").read_text() == "1"


def test_copy_refuses_tree_with_symlink(manager, safe, monkeypatch):
    (safe / "src").mkdir()
    real = safe / "src" / "real.txt"
    real.write_text("1")
    original = Path.is_symlink

    def pretend(self):
        return self == real.resolve() or original(self)

    monkeypatch.setattr(Path, "is_symlink", pretend)
    out = run_ok(manager, "copy_path", source="src", destination="dst")
    assert out.status == "failed" and "symbolic links" in out.message
    assert not (safe / "dst").exists()


def test_rename_asks_and_validates_new_name(manager, safe):
    (safe / "old.txt").write_text("x")
    out = run(manager, "rename_path", path="old.txt", new_name="new.txt")
    assert out.status == "confirmation_required" and out.message.startswith("Sir, can I rename ")
    assert manager.confirm(out.confirmation_token, True).status == "ok"
    assert (safe / "new.txt").exists() and not (safe / "old.txt").exists()

    (safe / "other.txt").write_text("y")
    for bad in ("sub/new.txt", "bad:name", "trailing."):
        res = run_ok(manager, "rename_path", path="new.txt", new_name=bad)
        assert res.status == "failed", bad
    assert run_ok(manager, "rename_path", path="other.txt", new_name="new.txt").status == "failed"
    assert run_ok(manager, "rename_path", path=".", new_name="whatever").status == "failed"


def test_organize_groups_by_type_without_overwriting(manager, safe):
    (safe / "a.txt").write_text("loose text")
    (safe / "b.jpg").write_bytes(b"jpg")
    (safe / "c.xyz").write_text("other")
    (safe / "Documents").mkdir()
    (safe / "Documents" / "a.txt").write_text("existing")

    pending = run(manager, "organize_folder")
    assert pending.status == "confirmation_required" and pending.message.startswith("Sir, can I organize ")
    done = manager.confirm(pending.confirmation_token, True)
    assert done.status == "ok" and done.data["organized"] == 3
    assert done.data["folders"] == ["Documents", "Images", "Other"]
    assert (safe / "Documents" / "a.txt").read_text() == "existing"
    assert (safe / "Documents" / "a (2).txt").read_text() == "loose text"
    assert (safe / "Images" / "b.jpg").exists()
    assert (safe / "Other" / "c.xyz").exists()

    empty = run_ok(manager, "organize_folder")
    assert empty.status == "ok" and empty.data["organized"] == 0


def test_organize_respects_maximum_file_count(manager, safe, monkeypatch):
    monkeypatch.setattr(files_mod, "MAX_ORGANIZE_FILES", 1)
    (safe / "a.txt").write_text("1")
    (safe / "b.txt").write_text("2")
    out = run_ok(manager, "organize_folder")
    assert out.status == "failed" and "more than 1 files" in out.message
    assert (safe / "a.txt").exists()

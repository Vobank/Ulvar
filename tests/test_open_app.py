"""open_app starts a program by name or path, never through a shell (run_command is behind allow_dangerous)."""
import subprocess

import skills


def _no_startfile(name):
    raise FileNotFoundError(name)


def test_a_shell_command_is_not_run(monkeypatch):
    calls = []
    monkeypatch.setattr(skills.os, "startfile", _no_startfile, raising=False)
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: calls.append((a, k)))
    out = skills.open_app("cmd /c echo pwned> pwned.txt")
    assert calls == []
    assert "запущено" not in out


def test_a_program_on_path_starts_without_a_shell(monkeypatch):
    calls = []
    monkeypatch.setattr(skills.os, "startfile", _no_startfile, raising=False)
    monkeypatch.setattr(skills.shutil, "which", lambda n: "/usr/bin/" + n if n == "notepad" else None)
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: calls.append((a, k)))
    skills.open_app("notepad")
    assert calls == [((["/usr/bin/notepad"],), {})]


def test_startfile_is_tried_first(monkeypatch):
    seen = []
    monkeypatch.setattr(skills.os, "startfile", seen.append, raising=False)
    assert "запущено" in skills.open_app("calc")
    assert seen == ["calc"]


def test_empty_name_is_an_error():
    assert "запущено" not in skills.open_app("  ")

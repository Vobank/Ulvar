"""Smoke tests: no network, GPU, API keys or Windows GUI needed."""
import compileall
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_all_python_files_compile():
    assert compileall.compile_dir(ROOT, quiet=1, force=True, rx=None, maxlevels=2,
                                  legacy=False, workers=1)


def test_persona_build_messages():
    import persona
    msgs = persona.build_messages([{"role": "user", "content": "hi"}])
    assert msgs[0]["role"] == "system" and msgs[0]["content"] == persona.SYSTEM_PROMPT
    assert msgs[-1] == {"role": "user", "content": "hi"}


def test_persona_custom_prompt_and_memory():
    import persona
    msgs = persona.build_messages([], memory_facts=["likes tea"], custom_prompt="  custom  ")
    assert msgs[0]["content"].startswith("custom")
    assert "- likes tea" in msgs[0]["content"]


def test_skills_registry_and_text_skills():
    import skills
    import skills_text  # noqa: F401  (registers the text skills)
    assert skills.SKILLS
    for name, meta in skills.SKILLS.items():
        assert callable(meta["func"]), name
        assert meta["category"] and meta["desc"], name
    fn = skills.SKILLS["unique_lines"]["func"]
    assert fn("a\nb\na") == "a\nb"
    assert skills.SKILLS["number_lines"]["func"]("x\ny") == "1. x\n2. y"
    assert skills.SKILLS["to_upper"]["func"]("abc") == "ABC"


@pytest.fixture
def store_in_tmp(tmp_path, monkeypatch):
    import store
    data = tmp_path / "data"
    monkeypatch.setattr(store, "DATA", str(data))
    monkeypatch.setattr(store, "CONV_DIR", str(data / "conversations"))
    monkeypatch.setattr(store, "KEY_FILE", str(data / ".key"))
    monkeypatch.setattr(store, "MEM_FILE", str(data / "memory.enc"))
    monkeypatch.setattr(store, "SETTINGS", str(data / "settings.json"))
    monkeypatch.setattr(store, "PROJECTS", str(data / "projects.enc"))
    monkeypatch.setattr(store, "RECENT", str(data / "recent.json"))
    store._ensure()
    return store


def test_store_conversation_is_encrypted_on_disk(store_in_tmp):
    store = store_in_tmp
    conv = store.new_conv()
    conv["messages"].append({"role": "user", "content": "secret-phrase-123"})
    store.save_conv(conv)
    with open(store._conv_path(conv["id"]), "rb") as f:
        raw = f.read()
    assert b"secret-phrase-123" not in raw
    assert store.get_conv(conv["id"])["messages"][0]["content"] == "secret-phrase-123"


def test_store_memory_roundtrip(store_in_tmp):
    store = store_in_tmp
    assert store.get_memory() == []
    store.add_memory("fact one")
    store.add_memory("fact one")  # duplicates are ignored
    assert store.get_memory() == ["fact one"]


def test_store_settings_defaults(store_in_tmp):
    s = store_in_tmp.get_settings()
    assert s["model"] == store_in_tmp.DEFAULT_SETTINGS["model"]

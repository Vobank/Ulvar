"""The local API accepts the app's own page and local programs, never another web site (CSRF, DNS rebinding)."""
import pytest

flask = pytest.importorskip("flask")


@pytest.fixture
def client(tmp_path, monkeypatch):
    import store
    data = tmp_path / "data"
    monkeypatch.setattr(store, "DATA", str(data))
    monkeypatch.setattr(store, "CONV_DIR", str(data / "conversations"))
    monkeypatch.setattr(store, "KEY_FILE", str(data / ".key"))
    monkeypatch.setattr(store, "MEM_FILE", str(data / "memory.enc"))
    monkeypatch.setattr(store, "SETTINGS", str(data / "settings.json"))
    monkeypatch.setattr(store, "PROJECTS", str(data / "projects.enc"))
    monkeypatch.setattr(store, "RECENT", str(data / "recent.json"))
    import server
    server.app.config["TESTING"] = True
    return server.app.test_client()


HOST = {"Host": "127.0.0.1:5099"}


def test_own_page_and_local_programs_are_served(client):
    assert client.get("/api/settings", headers=HOST).status_code == 200                       # curl, no browser headers
    own = dict(HOST, Origin="http://127.0.0.1:5099", **{"Sec-Fetch-Site": "same-origin"})
    assert client.post("/api/unlock", json={"pin": "x"}, headers=own).status_code == 200
    assert client.get("/api/settings", headers={"Host": "localhost:5099", "Sec-Fetch-Site": "same-origin"}).status_code == 200
    assert client.get("/", headers=HOST).status_code == 200


@pytest.mark.parametrize("headers", [
    {"Origin": "https://evil.example", "Sec-Fetch-Site": "cross-site"},
    {"Origin": "https://evil.example"},                       # an engine without Sec-Fetch-*
    {"Sec-Fetch-Site": "cross-site"},
    {"Sec-Fetch-Site": "same-site"},                          # another port of localhost
    {"Origin": "http://127.0.0.1:8080"},
    {"Origin": "null"},                                       # sandboxed iframe / file:// page
])
def test_other_sites_cannot_change_settings_or_start_the_agent(client, headers):
    h = dict(HOST, **headers)
    assert client.post("/api/settings", data='{"allow_dangerous": true}', content_type="text/plain", headers=h).status_code == 403
    assert client.post("/api/agent", json={"messages": []}, headers=h).status_code == 403
    assert client.get("/api/settings", headers=h).status_code == 403


@pytest.mark.parametrize("host", ["evil.example:5099", "attacker.test", "192.168.1.5:5099"])
def test_dns_rebinding_hosts_are_refused(client, host):
    assert client.get("/api/settings", headers={"Host": host}).status_code == 403
    assert client.get("/", headers={"Host": host}).status_code == 403


def test_settings_stay_unchanged_after_a_refused_request(client):
    import store
    client.post("/api/settings", json={"allow_dangerous": True},
                headers=dict(HOST, Origin="https://evil.example"))
    assert store.get_settings().get("allow_dangerous") is False


@pytest.mark.parametrize("host", ["127.0.0.1:5099", "LOCALHOST:5099", "localhost.:5099", "[::1]:5099", "127.0.0.1", "localhost"])
def test_local_host_spellings_are_served(client, host):
    assert client.get("/api/settings", headers={"Host": host}).status_code == 200


@pytest.mark.parametrize("host", ["127.0.0.1.evil.example:5099", "localhost.evil.example", "[::2]:5099", "0.0.0.0:5099"])
def test_look_alike_hosts_are_refused(client, host):
    assert client.get("/api/settings", headers={"Host": host}).status_code == 403

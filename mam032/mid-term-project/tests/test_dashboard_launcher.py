"""Check startup, server reuse and health failure behavior."""

import sys
from unittest.mock import MagicMock
from urllib.error import URLError

from scripts import launch_dashboard


def test_health_requires_streamlit_ok_response(monkeypatch):
    response = MagicMock()
    response.__enter__.return_value = response
    response.status = 200
    response.read.return_value = b"ok\n"
    monkeypatch.setattr(launch_dashboard, "urlopen", lambda *args, **kwargs: response)
    assert launch_dashboard.server_is_ready(8512)
    response.read.return_value = b"another service"
    assert not launch_dashboard.server_is_ready(8512)


def test_unavailable_server_is_not_ready(monkeypatch):
    def unavailable(*args, **kwargs):
        raise URLError("Connection refused")

    monkeypatch.setattr(launch_dashboard, "urlopen", unavailable)
    assert not launch_dashboard.server_is_ready(8512)


def test_running_dashboard_is_reused_without_starting_streamlit(monkeypatch, capsys):
    from streamlit.web import cli

    monkeypatch.setattr(launch_dashboard, "server_is_ready", lambda port: True)
    start = MagicMock()
    monkeypatch.setattr(cli, "main", start)
    assert launch_dashboard.main([]) == 0
    start.assert_not_called()
    assert "URL: http://127.0.0.1:8512/" in capsys.readouterr().out


def test_missing_dashboard_starts_correct_streamlit_entry(monkeypatch):
    from streamlit.web import cli

    monkeypatch.setattr(launch_dashboard, "server_is_ready", lambda port: False)
    monkeypatch.setattr(sys, "argv", ["launch_dashboard.py"])
    start = MagicMock()
    monkeypatch.setattr(cli, "main", start)
    assert launch_dashboard.main(["--port", "8513"]) == 0
    start.assert_called_once_with()
    assert sys.argv[:3] == ["streamlit", "run", str(launch_dashboard.ROOT / "app.py")]
    assert sys.argv[sys.argv.index("--server.port") + 1] == "8513"


def test_plain_python_uses_streamlit_launcher(monkeypatch):
    import app

    monkeypatch.setattr(app, "get_script_run_ctx", lambda **kwargs: None)
    launch = MagicMock(return_value=0)
    monkeypatch.setattr(app, "launch_dashboard", launch)
    assert app.main() == 0
    launch.assert_called_once_with(["--open-browser"])


def test_direct_run_opens_browser_for_existing_server(monkeypatch):
    monkeypatch.setattr(launch_dashboard, "server_is_ready", lambda port: True)
    browser = MagicMock()
    monkeypatch.setattr(launch_dashboard.webbrowser, "open", browser)
    assert launch_dashboard.main(["--open-browser"]) == 0
    browser.assert_called_once_with("http://127.0.0.1:8512/", new=2)

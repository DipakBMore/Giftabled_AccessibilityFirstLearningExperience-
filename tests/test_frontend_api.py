from types import SimpleNamespace
from unittest.mock import Mock

import requests
import pytest

from frontend import api


class StopRender(Exception):
    pass


@pytest.fixture
def ui(monkeypatch):
    state = SimpleNamespace(get=lambda key: None)
    errors = []

    def stop():
        raise StopRender

    monkeypatch.setattr(api, 'st', SimpleNamespace(session_state=state, error=errors.append, stop=stop))
    return errors


def test_reprocess_connection_failure_does_not_resubmit(monkeypatch, ui):
    send = Mock(side_effect=requests.ConnectionError())
    monkeypatch.setattr(api.requests, 'request', send)
    with pytest.raises(StopRender):
        api.call('POST', '/api/v1/sources/example/reprocess', timeout=600)
    assert send.call_count == 1
    assert 'check the source status' in ui[0]


def test_timeout_is_reported_separately(monkeypatch, ui):
    monkeypatch.setattr(api.requests, 'request', Mock(side_effect=requests.Timeout()))
    with pytest.raises(StopRender):
        api.call('POST', '/api/v1/sources/example/reprocess')
    assert 'too long' in ui[0]


def test_read_connection_failure_reports_backend_unavailable(monkeypatch, ui):
    monkeypatch.setattr(api.requests, 'request', Mock(side_effect=requests.ConnectionError()))
    with pytest.raises(StopRender):
        api.call('GET', '/api/v1/notebooks')
    assert 'Cannot reach the back end' in ui[0]

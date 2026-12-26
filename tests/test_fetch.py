import pytest
import requests

from chessodds import fetch


@pytest.mark.parametrize("error", [requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError])
def test_get_retries_dropped_connections(monkeypatch, error):
    ok = requests.Response()
    ok.status_code, ok._content = 200, b'{"a": 1}'
    replies = [error(), ok]

    def reply(*args, **kwargs):
        r = replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(fetch.session, "get", reply)
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)
    assert fetch.get("x") == {"a": 1}

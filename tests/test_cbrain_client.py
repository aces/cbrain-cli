import urllib.error
import urllib.request
from email.message import Message
from io import BytesIO
from unittest.mock import Mock

import pytest

import cbrain_cli.cli_utils as cu
from cbrain_cli.cli_utils import CbrainClient, CliApiError, CliValidationError, describe_error
from cbrain_cli.config import DEFAULT_TIMEOUT
from tests.conftest import TOKEN, URL, install_auth


@pytest.fixture
def debug_mode():
    """Enable debug mode for one test; always resets to False afterward."""
    cu.set_debug(True)
    yield
    cu.set_debug(False)


@pytest.fixture
def client():
    return CbrainClient(URL, TOKEN, user_id=42)


def test_strips_trailing_slash():
    assert CbrainClient(f"{URL}/", TOKEN).base_url == URL


@pytest.mark.parametrize(("timeout", "expected"), [(None, DEFAULT_TIMEOUT), (99, 99)])
def test_get_passes_timeout_to_opener(timeout, expected, capture_urlopen):
    configure, captured = capture_urlopen
    configure({})

    CbrainClient(URL, TOKEN, timeout=timeout).get("/tools")

    assert captured["timeout"] == expected


def test_from_credentials():
    install_auth(user_id=7)
    c = CbrainClient.from_credentials()
    assert c.base_url == URL and c.token == TOKEN and c.user_id == 7


def test_get(client, capture_urlopen):
    configure, captured = capture_urlopen
    configure({"id": 1})
    assert client.get("/tools") == {"id": 1}
    assert captured["headers"].get("Authorization") == f"Bearer {TOKEN}"


def test_get_params(client, capture_urlopen):
    configure, captured = capture_urlopen
    configure(raw_body=b"[]")
    client.get("/tools", params={"page": "1"})
    assert "page=1" in captured["url"]


def test_get_multiple_params(client, capture_urlopen):
    configure, captured = capture_urlopen
    configure(raw_body=b"[]")
    client.get("/tools", params={"page": "1", "per_page": "25"})
    assert "page=1" in captured["url"]
    assert "per_page=25" in captured["url"]


@pytest.mark.parametrize("absolute_url", [f"{URL}/tools", "https://example.test/tools"])
def test_get_absolute_url(client, capture_urlopen, absolute_url):
    configure, captured = capture_urlopen
    configure({"id": 1})
    client.get(absolute_url)
    assert captured["url"] == absolute_url


@pytest.mark.parametrize(
    ("base_url", "path"),
    [
        ("file:///tmp", "/tools"),
        ("ftp://example.test", "/tools"),
        (URL, "file:///tmp/tools"),
        (URL, "ftp://example.test/tools"),
    ],
)
def test_get_rejects_non_http_urls(base_url, path, monkeypatch):
    file_open = Mock()
    ftp_open = Mock()
    monkeypatch.setattr(urllib.request.FileHandler, "file_open", file_open)
    monkeypatch.setattr(urllib.request.FTPHandler, "ftp_open", ftp_open)

    with pytest.raises(CliValidationError, match="must use HTTP or HTTPS"):
        CbrainClient(base_url).get(path)

    file_open.assert_not_called()
    ftp_open.assert_not_called()


def test_get_rejects_redirect_to_ftp(client, monkeypatch):
    headers = Message()
    headers["Location"] = "ftp://example.test/tools"
    redirect = urllib.response.addinfourl(BytesIO(), headers, f"{URL}/tools", 302)
    redirect.msg = "Found"
    monkeypatch.setattr(urllib.request.HTTPHandler, "http_open", Mock(return_value=redirect))
    ftp_open = Mock()
    monkeypatch.setattr(urllib.request.FTPHandler, "ftp_open", ftp_open)

    with pytest.raises(CliValidationError, match="must use HTTP or HTTPS"):
        client.get("/tools")

    ftp_open.assert_not_called()


def test_get_relative_path_from_credentials(capture_urlopen):
    install_auth()
    configure, captured = capture_urlopen
    configure({})
    CbrainClient.from_credentials().get("/tools")
    assert captured["url"] == f"{URL}/tools"
    assert captured["headers"].get("Authorization") == f"Bearer {TOKEN}"


def test_get_wraps_http_error(client, capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=urllib.error.HTTPError(URL, 404, "Not Found", {}, None))
    with pytest.raises(CliApiError) as exc_info:
        client.get("/tools")
    assert exc_info.value.status == 404
    assert isinstance(exc_info.value.__cause__, urllib.error.HTTPError)


@pytest.mark.parametrize("method", ["get", "send", "post_form", "post_multipart"])
def test_non_utf8_body_reported_as_invalid_response(client, capture_urlopen, method):
    """A non-UTF-8 response body must not crash with a raw UnicodeDecodeError."""
    configure, _ = capture_urlopen
    configure(raw_body=b"\xff\xfe\x00bad")

    with pytest.raises(UnicodeDecodeError) as exc_info:
        if method == "get":
            client.get("/tools")
        elif method == "send":
            client.send("POST", "/tags", payload={})
        elif method == "post_form":
            client.post_form("/session", {"login": "u"})
        else:
            client.post_multipart("/userfiles", b"body", "multipart/form-data; boundary=x")

    message, _, _ = describe_error(exc_info.value)
    assert message == "Invalid response from server"


def test_send_post(client, capture_urlopen):
    configure, captured = capture_urlopen
    configure({"id": 5}, status=201)
    data, status = client.send("POST", "/tags", payload={"tag": {"name": "t"}})
    assert data == {"id": 5} and status == 201
    assert captured["headers"].get("Content-type") == "application/json"


def test_send_delete_empty_body(client, capture_urlopen):
    configure, captured = capture_urlopen
    configure(raw_body=b"")
    data, _ = client.send("DELETE", "/session")
    assert data == {} and captured["method"] == "DELETE"


def test_post_form(client, capture_urlopen):
    configure, captured = capture_urlopen
    configure({"cbrain_api_token": "tok"})
    result = client.post_form("/session", {"login": "u", "password": "p"})
    assert result["cbrain_api_token"] == "tok"
    assert b"login=u" in captured["data"]
    assert "Bearer" not in captured["headers"].get("Authorization", "")


def test_post_multipart(client, capture_urlopen):
    configure, captured = capture_urlopen
    configure({"id": 1}, status=201)
    data, status = client.post_multipart("/userfiles", b"body", "multipart/form-data; boundary=x")
    assert data == {"id": 1} and status == 201
    assert "multipart/form-data" in captured["headers"].get("Content-type", "")
    assert captured["headers"].get("Authorization") == f"Bearer {TOKEN}"


def test_debug_off_by_default(capsys):
    cu.debug_log("should not appear")
    assert capsys.readouterr().err == ""


def test_debug_lines_reach_stderr(debug_mode, capsys):
    cu.debug_log("hello world")
    assert "[DEBUG] hello world" in capsys.readouterr().err


def test_debug_no_token_in_output(debug_mode, client, capture_urlopen, capsys):
    configure, _ = capture_urlopen
    configure({})
    client.get("/tools")
    err = capsys.readouterr().err
    assert TOKEN not in err
    assert "[DEBUG]" in err

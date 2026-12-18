import json
import urllib.error
from urllib.parse import parse_qs, urlparse

import pytest

from cbrain_cli.cli_utils import CliApiError, CliValidationError
from cbrain_cli.data.tags import create_tag, delete_tag, list_tags, show_tag, update_tag
from cbrain_cli.formatter.tags_fmt import (
    print_tag_details,
    print_tag_operation_result,
    print_tags_list,
)
from tests.conftest import URL, install_auth, parse_json_output
from tests.conftest import make_args as _args


@pytest.fixture(autouse=True)
def _patch_locals():
    install_auth()


def _tag_args(**kwargs):
    return _args(name="mytag", user_id=1, group_id=2, **kwargs)


def test_list_tags_returns_list(mock_urlopen):
    mock_urlopen([{"id": 1, "name": "mytag"}])
    result = list_tags(_args())
    assert isinstance(result, list)
    assert result[0]["id"] == 1


def test_list_tags_empty_list_is_not_error(mock_urlopen):
    mock_urlopen([])
    assert list_tags(_args()) == []


def test_show_tag_missing_id_raises():
    with pytest.raises(CliValidationError):
        show_tag(_args(id=None))


def test_show_tag_returns_dict(mock_urlopen):
    mock_urlopen({"id": 5, "name": "mytag"})
    result = show_tag(_args(id=5))
    assert result["id"] == 5


def test_create_tag_missing_name_raises():
    with pytest.raises(CliValidationError):
        create_tag(_args(name=None, user_id=1, group_id=2))


def test_create_tag_returns_tuple_on_success(mock_urlopen):
    mock_urlopen({"id": 7, "name": "mytag"}, status=201)
    data, success, error_msg, status = create_tag(_tag_args())
    assert success is True
    assert status == 201
    assert data["id"] == 7


def test_update_tag_missing_tag_id_raises():
    with pytest.raises(CliValidationError):
        update_tag(_tag_args(tag_id=None))


def test_update_tag_returns_tuple_on_success(mock_urlopen):
    mock_urlopen({"id": 7, "name": "updated"}, status=200)
    data, success, error_msg, status = update_tag(_tag_args(tag_id=7))
    assert success is True


def test_delete_tag_missing_tag_id_raises():
    with pytest.raises(CliValidationError):
        delete_tag(_args(tag_id=None))


def test_delete_tag_returns_tuple_on_success(mock_urlopen):
    mock_urlopen({}, status=200)
    success, error_msg, status = delete_tag(_args(tag_id=7))
    assert success is True
    assert status == 200


# plan.md item 27, CBRAIN v8 checklist: Tags

TAG = {"id": 7, "name": "mytag", "user_id": 1, "group_id": 2}
TAG_BODY = {"tag": {"name": "mytag", "user_id": 1, "group_id": 2}}


def _http_error(code, reason):
    return urllib.error.HTTPError(URL, code, reason, {}, None)


# GET /tags


def test_list_tags_sends_get_with_pagination(capture_urlopen):
    configure, captured = capture_urlopen
    configure([TAG])

    result = list_tags(_args(page=2, per_page=10))

    url = urlparse(captured["url"])
    assert captured["method"] == "GET"
    assert url.path == "/tags"
    assert parse_qs(url.query) == {"page": ["2"], "per_page": ["10"]}
    assert captured["data"] is None
    assert result == [TAG]


def test_print_tags_list_text(capsys):
    print_tags_list([TAG], _args())

    out = capsys.readouterr().out
    assert "mytag" in out
    assert "Total: 1 tag(s)" in out


def test_print_tags_list_empty_text(capsys):
    print_tags_list([], _args())

    assert "No tags found." in capsys.readouterr().out


def test_print_tags_list_json(capsys):
    print_tags_list([TAG], _args(json=True))

    assert parse_json_output(capsys) == [TAG]


def test_print_tags_list_jsonl(capsys):
    other = {**TAG, "id": 8, "name": "other"}
    print_tags_list([TAG, other], _args(jsonl=True))

    lines = capsys.readouterr().out.strip().splitlines()
    assert [json.loads(line) for line in lines] == [TAG, other]


# POST /tags


def test_create_tag_sends_nested_fields(capture_urlopen):
    configure, captured = capture_urlopen
    configure(TAG, status=201)

    data, success, _, status = create_tag(_tag_args())

    assert captured["method"] == "POST"
    assert urlparse(captured["url"]).path == "/tags"
    assert json.loads(captured["data"]) == TAG_BODY
    assert (data, success, status) == (TAG, True, 201)


def test_create_tag_server_validation_error_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=_http_error(422, "Unprocessable Entity"))

    with pytest.raises(CliApiError) as exc_info:
        create_tag(_tag_args())

    assert exc_info.value.status == 422


# GET /tags/{id}


def test_show_tag_sends_requested_id(capture_urlopen):
    configure, captured = capture_urlopen
    configure(TAG)

    result = show_tag(_args(id=7))

    assert captured["method"] == "GET"
    assert urlparse(captured["url"]).path == "/tags/7"
    assert result == TAG


def test_show_tag_unknown_id_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=_http_error(404, "Not Found"))

    with pytest.raises(CliApiError) as exc_info:
        show_tag(_args(id=999))

    assert exc_info.value.status == 404


def test_print_tag_details_text(capsys):
    print_tag_details(TAG, _args())

    out = capsys.readouterr().out
    assert "TAG DETAILS" in out
    assert "mytag" in out


def test_print_tag_details_json(capsys):
    print_tag_details(TAG, _args(json=True))

    assert parse_json_output(capsys) == TAG


# PUT /tags/{id}


def test_update_tag_sends_complete_body(capture_urlopen):
    configure, captured = capture_urlopen
    configure(TAG)

    data, success, _, status = update_tag(_tag_args(tag_id=7))

    assert captured["method"] == "PUT"
    assert urlparse(captured["url"]).path == "/tags/7"
    assert json.loads(captured["data"]) == TAG_BODY
    assert (data, success, status) == (TAG, True, 200)


def test_print_tag_update_result_text(capsys):
    print_tag_operation_result("update", tag_id=7, success=True)

    assert "Tag 7 updated successfully!" in capsys.readouterr().out


# DELETE /tags/{id}


def test_delete_tag_sends_delete(capture_urlopen):
    configure, captured = capture_urlopen
    configure(TAG)

    delete_tag(_args(tag_id=7))

    assert captured["method"] == "DELETE"
    assert urlparse(captured["url"]).path == "/tags/7"


def test_delete_tag_empty_response_is_success(capture_urlopen):
    configure, _ = capture_urlopen
    configure(raw_body=b"", status=204)

    success, error_msg, status = delete_tag(_args(tag_id=7))

    assert (success, error_msg, status) == (True, None, 204)


def test_print_tag_delete_result_text(capsys):
    print_tag_operation_result("delete", tag_id=7, success=True)

    assert "Tag 7 deleted successfully!" in capsys.readouterr().out

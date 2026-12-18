import json
import urllib.error
from urllib.parse import parse_qs, urlsplit

import pytest

from cbrain_cli.cli_utils import CliApiError, CliValidationError
from cbrain_cli.data.tasks import list_tasks, show_task
from cbrain_cli.formatter.tasks_fmt import print_task_data, print_task_details
from tests.conftest import URL, install_auth, make_args, parse_json_output


@pytest.fixture(autouse=True)
def _patch_tasks_locals():
    install_auth()


def make_task_args(**kwargs):
    kwargs.setdefault("filter_name", None)
    kwargs.setdefault("bourreau_id", None)
    return make_args(**kwargs)


@pytest.mark.parametrize(
    "filter_name,bourreau_id,raises",
    [
        (None, None, False),
        ("bourreau_id", 7, False),
        ("bourreau_id", None, True),
        (None, 7, True),
    ],
)
def test_list_tasks_filter_validation(filter_name, bourreau_id, raises, mock_urlopen):
    if not raises:
        mock_urlopen([{"id": 1}])
    args = make_task_args(filter_name=filter_name, bourreau_id=bourreau_id)
    if raises:
        with pytest.raises(CliValidationError):
            list_tasks(args)
    else:
        result = list_tasks(args)
        assert isinstance(result, list)


def test_list_tasks_empty_list_is_not_error(mock_urlopen):
    """Empty list response must not raise — empty-list regression."""
    mock_urlopen([])
    assert list_tasks(make_task_args()) == []


def test_show_task_missing_id_raises():
    with pytest.raises(CliValidationError):
        show_task(make_task_args(task=None))


def test_show_task_returns_dict(mock_urlopen):
    mock_urlopen({"id": 2, "type": "CbrainTask::Diagnostics"})
    result = show_task(make_task_args(task=2))
    assert result["id"] == 2


def test_list_tasks_sends_bourreau_id_query(capture_urlopen):
    configure, captured = capture_urlopen
    configure([])
    list_tasks(make_task_args(filter_name="bourreau_id", bourreau_id=7))
    assert "bourreau_id=7" in captured["url"]


def test_list_tasks_rejects_kebab_filter_name():
    with pytest.raises(CliValidationError):
        list_tasks(make_task_args(filter_name="bourreau-id", bourreau_id=7))


def test_list_tasks_unsupported_filter_raises():
    with pytest.raises(CliValidationError):
        list_tasks(make_task_args(filter_name="other", bourreau_id=1))


def test_operation_task_returns_data(capture_urlopen):
    configure, captured = capture_urlopen
    configure({"status": "ok"})
    from cbrain_cli.data.tasks import operation_task

    args = make_task_args(operation="terminate", task_id=[1, 2])
    assert operation_task(args) == {"status": "ok"}
    assert json.loads(captured["data"]) == {
        "operation": "terminate",
        "tasklist": [1, 2],
    }


def test_operation_task_requires_operation():
    from cbrain_cli.data.tasks import operation_task

    with pytest.raises(CliValidationError, match="Operation is required"):
        operation_task(make_task_args(task_id=[1]))


def test_operation_task_requires_task_or_batch():
    from cbrain_cli.data.tasks import operation_task

    with pytest.raises(CliValidationError, match="--task-id"):
        operation_task(make_task_args(operation="hold"))


def test_operation_task_optional_flags(capture_urlopen):
    configure, captured = capture_urlopen
    configure({"ok": True})
    from cbrain_cli.data.tasks import operation_task

    operation_task(
        make_task_args(
            operation="duplicate",
            task_id=[5],
            batch_id=[9],
            dup_bourreau_id=3,
            archive_dp_id=15,
            nozip=True,
        )
    )
    assert json.loads(captured["data"]) == {
        "operation": "duplicate",
        "tasklist": [5],
        "batch_ids": [9],
        "dup_bourreau_id": 3,
        "archive_dp_id": 15,
        "nozip": True,
    }


# Focused tests for `task list` and `task show` (mocked HTTP, current server behavior)

TASK = {
    "id": 2,
    "type": "BoutiquesTask::Diagnostics",
    "status": "Completed",
    "user_id": 3,
    "group_id": 4,
    "bourreau_id": 7,
    "tool_config_id": 11,
    "batch_id": 5,
}


def _http_error(code, reason):
    return urllib.error.HTTPError(URL, code, reason, {}, None)


# GET /tasks


def test_list_tasks_sends_get_tasks(capture_urlopen):
    configure, captured = capture_urlopen
    configure([TASK])

    result = list_tasks(make_task_args())

    assert captured["method"] == "GET"
    assert urlsplit(captured["url"]).path == "/tasks"
    assert captured["data"] is None
    assert captured["headers"].get("Authorization") == "Bearer test-token"
    assert result == [TASK]


def test_list_tasks_sends_filter_and_pagination_together(capture_urlopen):
    configure, captured = capture_urlopen
    configure([])
    args = make_task_args(filter_name="bourreau_id", bourreau_id=7, page=2, per_page=50)

    list_tasks(args)

    query = parse_qs(urlsplit(captured["url"]).query)
    assert query == {"bourreau_id": ["7"], "page": ["2"], "per_page": ["50"]}


def test_list_tasks_server_error_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=_http_error(500, "Internal Server Error"))

    with pytest.raises(CliApiError) as exc_info:
        list_tasks(make_task_args())

    assert exc_info.value.status == 500
    assert isinstance(exc_info.value.__cause__, urllib.error.HTTPError)


def test_print_task_data_text(capsys):
    print_task_data([TASK], make_task_args())

    out = capsys.readouterr().out
    assert "Completed" in out
    assert "Diagnostics" in out
    assert "BoutiquesTask::" not in out
    assert "Total: 1 task(s)" in out


def test_print_task_data_empty_text(capsys):
    print_task_data([], make_task_args())

    assert "No tasks found." in capsys.readouterr().out


def test_print_task_data_json(capsys):
    print_task_data([TASK], make_task_args(json=True))

    assert parse_json_output(capsys) == [TASK]


def test_print_task_data_jsonl(capsys):
    other = {**TASK, "id": 3, "status": "Failed"}
    print_task_data([TASK, other], make_task_args(jsonl=True))

    lines = capsys.readouterr().out.strip().splitlines()
    assert [json.loads(line) for line in lines] == [TASK, other]


# GET /tasks/{id}


def test_show_task_sends_requested_id(capture_urlopen):
    configure, captured = capture_urlopen
    configure(TASK)

    result = show_task(make_task_args(task=2))

    assert captured["method"] == "GET"
    assert urlsplit(captured["url"]).path == "/tasks/2"
    assert result == TASK
    assert result["status"] == "Completed"


def test_show_task_missing_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=_http_error(404, "Not Found"))

    with pytest.raises(CliApiError) as exc_info:
        show_task(make_task_args(task=999))

    assert exc_info.value.status == 404
    assert isinstance(exc_info.value.__cause__, urllib.error.HTTPError)


def test_show_task_inaccessible_raises(capture_urlopen):
    configure, _ = capture_urlopen
    configure(side_effect=_http_error(403, "Forbidden"))

    with pytest.raises(CliApiError) as exc_info:
        show_task(make_task_args(task=99))

    assert exc_info.value.status == 403
    assert isinstance(exc_info.value.__cause__, urllib.error.HTTPError)


def test_print_task_details_text(capsys):
    print_task_details(TASK, make_task_args())

    out = capsys.readouterr().out
    assert "OWNERSHIP & ASSIGNMENT" in out
    assert "Completed" in out
    assert "BoutiquesTask::Diagnostics" in out


def test_print_task_details_json(capsys):
    print_task_details(TASK, make_task_args(json=True))

    assert parse_json_output(capsys) == TASK


def test_print_task_details_jsonl(capsys):
    print_task_details(TASK, make_task_args(jsonl=True))

    lines = capsys.readouterr().out.strip().splitlines()
    assert [json.loads(line) for line in lines] == [TASK]

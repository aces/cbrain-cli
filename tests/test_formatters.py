import pytest

from cbrain_cli.formatter import projects_fmt, tags_fmt, tasks_fmt, tool_configs_fmt
from tests.conftest import make_args, parse_json_output


def test_print_projects_list_empty_normal(capsys):
    projects_fmt.print_projects_list([], make_args())
    assert "No projects found." in capsys.readouterr().out


def test_print_projects_list_empty_json(capsys):
    projects_fmt.print_projects_list([], make_args(json=True))
    assert parse_json_output(capsys) == []


def test_print_projects_list_empty_jsonl(capsys):
    projects_fmt.print_projects_list([], make_args(jsonl=True))
    assert capsys.readouterr().out.strip() == ""


def test_print_projects_list_json(capsys):
    data = [{"id": 1, "type": "Group", "name": "Alpha"}]
    projects_fmt.print_projects_list(data, make_args(json=True))
    result = parse_json_output(capsys)
    assert result[0]["name"] == "Alpha"


def test_print_no_project_normal(capsys):
    projects_fmt.print_no_project(make_args())
    assert "No current project set" in capsys.readouterr().out


def test_print_no_project_json(capsys):
    projects_fmt.print_no_project(make_args(json=True))
    result = parse_json_output(capsys)
    assert result["current_group_id"] is None


def test_print_unswitch_result_json(capsys):
    result = {
        "previous_group_id": 5,
        "previous_group_name": "Alpha",
        "current_group_id": None,
    }
    projects_fmt.print_unswitch_result(result, make_args(json=True))
    parsed = parse_json_output(capsys)
    assert parsed["previous_group_id"] == 5


def test_print_task_data_empty_normal(capsys):
    tasks_fmt.print_task_data([], make_args())
    assert "No tasks found." in capsys.readouterr().out


def test_print_task_data_empty_json(capsys):
    tasks_fmt.print_task_data([], make_args(json=True))
    assert parse_json_output(capsys) == []


def test_print_task_data_json(capsys):
    data = [{"id": 2, "type": "BoutiquesTask::X", "status": "Done"}]
    tasks_fmt.print_task_data(data, make_args(json=True))
    result = parse_json_output(capsys)
    assert result[0]["id"] == 2


def test_print_task_details_json(capsys):
    data = {"id": 9, "type": "CbrainTask::Diagnostics", "status": "Ready"}
    tasks_fmt.print_task_details(data, make_args(json=True))
    result = parse_json_output(capsys)
    assert result["status"] == "Ready"


def test_print_tags_list_empty_normal(capsys):
    tags_fmt.print_tags_list([], make_args())
    assert "No tags found." in capsys.readouterr().out


def test_print_tags_list_empty_json(capsys):
    tags_fmt.print_tags_list([], make_args(json=True))
    assert parse_json_output(capsys) == []


def test_print_tags_list_json(capsys):
    data = [{"id": 1, "name": "mytag", "user_id": 2, "group_id": 3}]
    tags_fmt.print_tags_list(data, make_args(json=True))
    result = parse_json_output(capsys)
    assert result[0]["name"] == "mytag"


def test_print_tools_list_empty_normal(capsys):
    from cbrain_cli.formatter import tools_fmt

    tools_fmt.print_tools_list([], make_args())
    assert "No tools found." in capsys.readouterr().out


def test_print_tools_list_with_data(capsys):
    from cbrain_cli.formatter import tools_fmt

    data = [{"id": 1, "name": "T", "category": "C", "description": "desc"}]
    tools_fmt.print_tools_list(data, make_args())
    assert "Found 1 tools" in capsys.readouterr().out


def test_print_tool_details_normal(capsys):
    from cbrain_cli.formatter import tools_fmt

    tools_fmt.print_tool_details({"id": 1, "name": "T"}, make_args())
    assert "TOOL DETAILS" in capsys.readouterr().out


def test_print_files_list_empty(capsys):
    from cbrain_cli.formatter import files_fmt

    files_fmt.print_files_list([], make_args())
    assert "No files found." in capsys.readouterr().out


def test_print_file_details_with_flags(capsys):
    from cbrain_cli.formatter import files_fmt

    files_fmt.print_file_details(
        {"id": 1, "description": "d", "hidden": True, "immutable": True, "archived": True},
        make_args(),
    )
    out = capsys.readouterr().out
    assert "description: d" in out
    assert "hidden: True" in out


def test_print_upload_result_success(capsys):
    from cbrain_cli.formatter import files_fmt

    files_fmt.print_upload_result({"notice": "saved"}, 201, "f.txt", 12, 3)
    out = capsys.readouterr().out
    assert "uploaded successfully" in out
    assert "saved" in out


def test_print_move_copy_result_success(capsys):
    from cbrain_cli.formatter import files_fmt

    files_fmt.print_move_copy_result(
        {"message": "queued", "background_activity_id": 9}, 200, "copy"
    )
    out = capsys.readouterr().out
    assert "queued" in out
    assert "Background activity ID: 9" in out


def test_print_delete_result_normal(capsys):
    from cbrain_cli.formatter import files_fmt

    files_fmt.print_delete_result({"message": "deleted"}, make_args())
    assert "deleted" in capsys.readouterr().out


def test_print_providers_list_empty(capsys):
    from cbrain_cli.formatter import data_providers_fmt

    data_providers_fmt.print_providers_list([], make_args())
    assert "No data providers found." in capsys.readouterr().out


def test_print_provider_details_normal(capsys):
    from cbrain_cli.formatter import data_providers_fmt

    data_providers_fmt.print_provider_details({"id": 1, "name": "DP", "type": "Ssh"}, make_args())
    assert "DATA PROVIDER DETAILS" in capsys.readouterr().out


@pytest.mark.parametrize(("is_alive", "status"), [(True, "alive"), (False, "not alive")])
def test_print_provider_is_alive_normal(is_alive, status, capsys):
    from cbrain_cli.formatter import data_providers_fmt

    data_providers_fmt.print_provider_is_alive({"is_alive": is_alive}, make_args(id=15))
    assert capsys.readouterr().out == f"Data provider 15 is {status}.\n"


def test_print_delete_unregistered_result_normal(capsys):
    from cbrain_cli.formatter import data_providers_fmt

    data_providers_fmt.print_delete_unregistered_result(
        {
            "notice": "Deleting 2 userfile(s) in background.\n"
            "Deleting 3 unregistered file(s) in background.\n",
            "error": None,
            "num_erased": 2,
            "num_unregistered": 3,
            "background_activity_destroy_file_id": 41,
            "background_activity_destroy_unregistered_file_id": 42,
        },
        make_args(id=15),
    )
    assert capsys.readouterr().out.splitlines() == [
        "Deleting 2 userfile(s) in background.",
        "Deleting 3 unregistered file(s) in background.",
        "Background activity ID: 41",
        "Background activity ID: 42",
    ]


@pytest.mark.parametrize(
    ("formatter", "data"),
    [
        ("print_provider_is_alive", {"is_alive": True}),
        (
            "print_delete_unregistered_result",
            {"notice": "", "error": "No files selected, or that can be deleted.", "num_erased": 0},
        ),
    ],
)
@pytest.mark.parametrize("mode", ["json", "jsonl"])
def test_data_provider_operation_machine_output(formatter, data, mode, capsys):
    from cbrain_cli.formatter import data_providers_fmt

    getattr(data_providers_fmt, formatter)(data, make_args(id=15, **{mode: True}))
    assert parse_json_output(capsys) == data


def test_print_tool_configs_list_empty(capsys):
    tool_configs_fmt.print_tool_configs_list([], make_args())
    assert "No tool configurations found." in capsys.readouterr().out


def test_print_tool_config_details_normal(capsys):
    tool_configs_fmt.print_tool_config_details({"id": 1, "description": "cfg"}, make_args())
    assert "id: 1" in capsys.readouterr().out


def test_print_boutiques_descriptor(capsys):
    tool_configs_fmt.print_boutiques_descriptor({"name": "Tool"}, make_args())
    assert '"name": "Tool"' in capsys.readouterr().out


def test_print_activities_list_with_data(capsys):
    from cbrain_cli.formatter import background_activities_fmt

    data = [
        {
            "id": 1,
            "user_id": 2,
            "remote_resource_id": 3,
            "status": "Done",
            "created_at": "2024-01-01T12:00:00.000Z",
            "items": [1, 2],
            "num_successes": 2,
            "num_failures": 0,
        }
    ]
    background_activities_fmt.print_activities_list(data, make_args())
    assert "Done" in capsys.readouterr().out


def test_print_activity_details_normal(capsys):
    from cbrain_cli.formatter import background_activities_fmt

    background_activities_fmt.print_activity_details({"id": 1, "status": "Done"}, make_args())
    assert "BACKGROUND ACTIVITY DETAILS" in capsys.readouterr().out


def test_print_resources_list_with_data(capsys):
    from cbrain_cli.formatter import remote_resources_fmt

    remote_resources_fmt.print_resources_list(
        [{"id": 1, "name": "rr", "online": True, "read_only": False}], make_args()
    )
    assert "REMOTE RESOURCES" in capsys.readouterr().out


def test_print_resource_details_normal(capsys):
    from cbrain_cli.formatter import remote_resources_fmt

    remote_resources_fmt.print_resource_details({"id": 1, "name": "rr"}, make_args())
    assert "REMOTE RESOURCE DETAILS" in capsys.readouterr().out


def test_print_tag_details_normal(capsys):
    tags_fmt.print_tag_details({"id": 1, "name": "t"}, make_args())
    assert "TAG DETAILS" in capsys.readouterr().out


def test_print_tag_operation_result_success(capsys):
    tags_fmt.print_tag_operation_result("create", success=True)
    assert "created successfully" in capsys.readouterr().out


def test_print_tag_operation_result_failure_json_includes_error(capsys):
    tags_fmt.print_tag_operation_result(
        "create", success=False, error_msg="name taken", args=make_args(json=True)
    )
    result = parse_json_output(capsys)
    assert result["error"] == "name taken"


def test_print_projects_list_with_data(capsys):
    projects_fmt.print_projects_list([{"id": 1, "type": "Group", "name": "A"}], make_args())
    assert "Group" in capsys.readouterr().out


def test_print_project_details_normal(capsys):
    projects_fmt.print_project_details(
        {"id": 1, "name": "A", "description": "line1\nline2"}, make_args()
    )
    out = capsys.readouterr().out
    assert "PROJECT DETAILS" in out
    assert "line1" in out


def test_print_unswitch_result_normal(capsys):
    projects_fmt.print_unswitch_result(
        {"previous_group_id": 5, "previous_group_name": "Alpha"}, make_args()
    )
    assert "Cleared current project" in capsys.readouterr().out


def test_print_task_data_normal_with_rows(capsys):
    tasks_fmt.print_task_data(
        [
            {
                "id": 1,
                "type": "BoutiquesTask::X",
                "status": "Done",
                "bourreau_id": 2,
                "user_id": 3,
                "group_id": 4,
            }
        ],
        make_args(),
    )
    assert "Total: 1 task(s)" in capsys.readouterr().out


def test_print_task_details_normal(capsys):
    tasks_fmt.print_task_details(
        {"id": 1, "type": "T", "status": "Ready", "description": "note", "params": {"k": "v"}},
        make_args(),
    )
    out = capsys.readouterr().out
    assert "Ready" in out
    assert "PARAMETERS" in out


def test_print_task_operation_result_summary(capsys):
    tasks_fmt.print_task_operation_result(
        {
            "success_list": [1, 2],
            "skipped_list": {"Tasks have incompatible states": [3]},
            "failed_list": {},
            "bac_ids": [33],
        },
        make_args(operation="terminate"),
    )
    out = capsys.readouterr().out
    assert "Operation: terminate" in out
    assert "Succeeded: 2" in out
    assert "Skipped:   1" in out
    assert "3" in out
    assert "33" in out
    assert "cbrain background show" in out


def test_print_task_operation_result_message(capsys):
    tasks_fmt.print_task_operation_result(
        {"message": "No tasks selected"},
        make_args(),
    )
    assert capsys.readouterr().out.strip() == "No tasks selected"


def test_print_task_operation_result_json(capsys):
    data = {"success_list": [1], "bac_ids": [9]}
    tasks_fmt.print_task_operation_result(data, make_args(json=True))
    assert parse_json_output(capsys) == data


@pytest.mark.parametrize(
    "formatter",
    [
        tags_fmt.print_tags_list,
        tool_configs_fmt.print_tool_configs_list,
        tool_configs_fmt.print_tool_config_details,
        tool_configs_fmt.print_boutiques_descriptor,
    ],
)
def test_formatters_skip_none_results(formatter, capsys):
    formatter(None, make_args())
    assert capsys.readouterr().out == ""


def test_print_tags_list_with_data(capsys):
    tags_fmt.print_tags_list(
        [{"id": 7, "name": "reviewed", "user_id": 2, "group_id": 3}], make_args()
    )
    output = capsys.readouterr().out
    assert "TAGS" in output
    assert "reviewed" in output
    assert "Total: 1 tag(s)" in output


@pytest.mark.parametrize("operation", ["update", "delete"])
def test_print_tag_operation_result_with_id(operation, capsys):
    tags_fmt.print_tag_operation_result(operation, tag_id=7)
    assert capsys.readouterr().out == f"Tag 7 {operation}d successfully!\n"


@pytest.mark.parametrize(
    ("error", "message"),
    [("name taken", "name taken"), (None, "Tag create failed with status: 409")],
)
def test_print_tag_operation_error_normal(error, message, capsys):
    tags_fmt.print_tag_operation_result(
        "create", success=False, error_msg=error, response_status=409
    )
    assert capsys.readouterr().out == f"{message}\n"


def test_print_tool_configs_list_with_defaults(capsys):
    tool_configs_fmt.print_tool_configs_list(
        [{"id": 7, "version_name": "stable", "description": "Default configuration"}],
        make_args(),
    )
    output = capsys.readouterr().out
    assert next(line for line in output.splitlines() if "stable" in line).split() == [
        "7",
        "stable",
        "1",
        "Default",
        "configuration",
    ]
    assert "Total: 1 configuration(s)" in output


@pytest.mark.parametrize(
    ("formatter", "data"),
    [
        (tags_fmt.print_tag_details, {"id": 7, "name": "reviewed"}),
        (tool_configs_fmt.print_tool_configs_list, [{"id": 7}]),
        (tool_configs_fmt.print_tool_config_details, {"id": 7}),
        (tool_configs_fmt.print_boutiques_descriptor, {"name": "Tool"}),
    ],
)
@pytest.mark.parametrize("mode", ["json", "jsonl"])
def test_tag_and_tool_config_machine_output(formatter, data, mode, capsys):
    formatter(data, make_args(**{mode: True}))
    assert parse_json_output(capsys) == (
        data[0] if isinstance(data, list) and mode == "jsonl" else data
    )


def test_empty_tool_config_details_and_descriptor(capsys):
    tool_configs_fmt.print_tool_config_details({}, make_args())
    tool_configs_fmt.print_boutiques_descriptor({}, make_args())
    assert capsys.readouterr().out.splitlines() == [
        "No tool configuration found.",
        "No Boutiques descriptor found.",
    ]

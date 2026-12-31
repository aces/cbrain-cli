from cbrain_cli import endpoints


def test_background_activity_paths():
    assert endpoints.BACKGROUND_ACTIVITIES == "/background_activities"
    assert endpoints.background_activity(6) == "/background_activities/6"


def test_data_provider_paths():
    assert endpoints.DATA_PROVIDERS == "/data_providers"
    assert endpoints.data_provider(2) == "/data_providers/2"
    assert endpoints.data_provider_is_alive(2) == "/data_providers/2/is_alive"


def test_userfile_paths():
    assert endpoints.USERFILES == "/userfiles"
    assert endpoints.USERFILES_CHANGE_PROVIDER == "/userfiles/change_provider"
    assert endpoints.USERFILES_COMPRESS == "/userfiles/compress"
    assert endpoints.USERFILES_DELETE_FILES == "/userfiles/delete_files"
    assert endpoints.USERFILES_UNCOMPRESS == "/userfiles/uncompress"
    assert endpoints.userfile(4) == "/userfiles/4"


def test_group_paths():
    assert endpoints.GROUPS == "/groups"
    assert endpoints.GROUPS_SWITCH == "/groups/switch"
    assert endpoints.group(9) == "/groups/9"


def test_bourreau_paths():
    assert endpoints.BOURREAUX == "/bourreaux"
    assert endpoints.bourreau(7) == "/bourreaux/7"


def test_tag_paths():
    assert endpoints.TAGS == "/tags"
    assert endpoints.tag(17) == "/tags/17"
    assert endpoints.tag("17") == "/tags/17"


def test_task_paths():
    assert endpoints.TASKS == "/tasks"
    assert endpoints.TASKS_OPERATION == "/tasks/operation"
    assert endpoints.task(1) == "/tasks/1"
    assert endpoints.task("1") == "/tasks/1"


def test_tool_config_paths():
    assert endpoints.TOOL_CONFIGS == "/tool_configs"
    assert endpoints.tool_config(3) == "/tool_configs/3"
    assert endpoints.tool_config_boutiques_descriptor(3) == "/tool_configs/3/boutiques_descriptor"


def test_tool_paths():
    assert endpoints.TOOLS == "/tools"


def test_session_path():
    assert endpoints.SESSION == "/session"


def test_user_paths():
    assert endpoints.USERS == "/users"
    assert endpoints.user(5) == "/users/5"

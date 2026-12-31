"""CBRAIN API endpoint paths used by the CLI.

Paths are relative to the server base URL and are passed to ``CbrainClient``.
"""

# Background activities
BACKGROUND_ACTIVITIES = "/background_activities"


def background_activity(activity_id):
    return f"{BACKGROUND_ACTIVITIES}/{activity_id}"


# Data providers
DATA_PROVIDERS = "/data_providers"


def data_provider(data_provider_id):
    return f"{DATA_PROVIDERS}/{data_provider_id}"


def data_provider_is_alive(data_provider_id):
    return f"{data_provider(data_provider_id)}/is_alive"


# Files
USERFILES = "/userfiles"
USERFILES_CHANGE_PROVIDER = f"{USERFILES}/change_provider"
USERFILES_COMPRESS = f"{USERFILES}/compress"
USERFILES_DELETE_FILES = f"{USERFILES}/delete_files"
USERFILES_UNCOMPRESS = f"{USERFILES}/uncompress"


def userfile(file_id):
    return f"{USERFILES}/{file_id}"


# Projects (CBRAIN groups)
GROUPS = "/groups"
GROUPS_SWITCH = f"{GROUPS}/switch"


def group(group_id):
    return f"{GROUPS}/{group_id}"


# Remote resources (CBRAIN bourreaux)
BOURREAUX = "/bourreaux"


def bourreau(resource_id):
    return f"{BOURREAUX}/{resource_id}"


# Session
SESSION = "/session"


# Tags
TAGS = "/tags"


def tag(tag_id):
    return f"{TAGS}/{tag_id}"


# Tasks
TASKS = "/tasks"
TASKS_OPERATION = f"{TASKS}/operation"


def task(task_id):
    return f"{TASKS}/{task_id}"


# Tool configs
TOOL_CONFIGS = "/tool_configs"


def tool_config(config_id):
    return f"{TOOL_CONFIGS}/{config_id}"


def tool_config_boutiques_descriptor(config_id):
    return f"{tool_config(config_id)}/boutiques_descriptor"


# Tools
TOOLS = "/tools"


# Users
USERS = "/users"


def user(user_id):
    return f"{USERS}/{user_id}"

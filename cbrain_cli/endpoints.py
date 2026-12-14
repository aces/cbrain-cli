"""CBRAIN API endpoint paths used by the CLI.

Paths are relative to the server base URL and are passed to ``CbrainClient``.
"""

# Tags
TAGS = "/tags"


def tag(tag_id):
    return f"{TAGS}/{tag_id}"


# Tasks
TASKS = "/tasks"
TASKS_OPERATION = f"{TASKS}/operation"


def task(task_id):
    return f"{TASKS}/{task_id}"

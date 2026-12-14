from cbrain_cli import endpoints


def test_tag_paths():
    assert endpoints.TAGS == "/tags"
    assert endpoints.tag(17) == "/tags/17"
    assert endpoints.tag("17") == "/tags/17"


def test_task_paths():
    assert endpoints.TASKS == "/tasks"
    assert endpoints.TASKS_OPERATION == "/tasks/operation"
    assert endpoints.task(1) == "/tasks/1"
    assert endpoints.task("1") == "/tasks/1"

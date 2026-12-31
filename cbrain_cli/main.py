"""
Setup and commands for the CBRAIN CLI command line interface.
"""

import argparse
import sys

from cbrain_cli import cli_utils
from cbrain_cli import config as cbrain_config
from cbrain_cli.cli_utils import (
    PAGINATABLE_ACTIONS,
    CliValidationError,
    handle_errors,
    is_authenticated,
    pagination,
    report_error,
    set_debug,
    version_info,
)
from cbrain_cli.data.tasks import TASK_OPERATIONS
from cbrain_cli.handlers import (
    handle_background_list,
    handle_background_show,
    handle_dataprovider_delete_unregistered,
    handle_dataprovider_is_alive,
    handle_dataprovider_list,
    handle_dataprovider_show,
    handle_file_compress,
    handle_file_copy,
    handle_file_delete,
    handle_file_list,
    handle_file_move,
    handle_file_show,
    handle_file_uncompress,
    handle_file_upload,
    handle_project_list,
    handle_project_show,
    handle_project_switch,
    handle_project_unswitch,
    handle_remote_resource_list,
    handle_remote_resource_show,
    handle_tag_create,
    handle_tag_delete,
    handle_tag_list,
    handle_tag_show,
    handle_tag_update,
    handle_task_list,
    handle_task_operation,
    handle_task_show,
    handle_tool_config_boutiques_descriptor,
    handle_tool_config_list,
    handle_tool_config_show,
    handle_tool_list,
    handle_tool_show,
)
from cbrain_cli.sessions import create_session, list_sessions, logout_session, switch_session
from cbrain_cli.users import whoami_user


def build_parser():
    """
    Build and return the CBRAIN CLI argument parser and command subparsers.

    Returns
    -------
    tuple
        (parser, command_parsers) where command_parsers maps command names
        to their top-level subparsers for help display.
    """
    parser = argparse.ArgumentParser(description="CBRAIN CLI")
    parser.add_argument("-j", "--json", action="store_true", help="Output in JSON format")
    parser.add_argument(
        "-jl",
        "--jsonl",
        action="store_true",
        help="Output in JSONL format (one JSON object per line)",
    )
    parser.add_argument(
        "--debug",
        "--verbose",
        dest="debug",
        action="store_true",
        help="Print sanitized request/response diagnostics to stderr",
    )
    parser.add_argument(
        "--session",
        type=str,
        default=None,
        help="Session name to use (default: active session, or 'default')",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Version command
    version_parser = subparsers.add_parser("version", help="Show CLI version")
    version_parser.set_defaults(func=handle_errors(version_info))

    # MARK: Session commands (top-level)
    # Create new session.
    login_parser = subparsers.add_parser("login", help="Login to CBRAIN")
    login_parser.add_argument(
        "--session", type=str, default=argparse.SUPPRESS, help="Session name to use"
    )
    login_parser.add_argument("-u", "--username", type=str, help="CBRAIN username")
    login_parser.add_argument("-s", "--server", type=str, help="CBRAIN server URL")
    login_parser.set_defaults(func=handle_errors(create_session))

    # Logout session.
    logout_parser = subparsers.add_parser("logout", help="Logout from CBRAIN")
    logout_parser.add_argument(
        "--session",
        type=str,
        default=argparse.SUPPRESS,
        help="Session name to logout (default: all sessions)",
    )
    logout_parser.set_defaults(func=handle_errors(logout_session))

    # Show current session.
    whoami_parser = subparsers.add_parser("whoami", help="Show current session")
    whoami_parser.add_argument(
        "--session", type=str, default=argparse.SUPPRESS, help="Session name to show"
    )
    whoami_parser.add_argument("-v", "--version", action="store_true", help="Show version")
    whoami_parser.set_defaults(func=handle_errors(whoami_user))

    # Switch active session.
    switch_session_parser = subparsers.add_parser(
        "switch_session",
        help="Switch the default session (e.g. cbrain switch_session prod)",
    )
    switch_session_parser.add_argument(
        "session_target",
        type=str,
        help="Name of the session to make the default",
    )
    switch_session_parser.set_defaults(func=handle_errors(switch_session))

    # Session management sub-commands.
    session_parser = subparsers.add_parser("session", help="Session management")
    session_subparsers = session_parser.add_subparsers(dest="action", help="Session actions")
    session_list_parser = session_subparsers.add_parser("list", help="List all saved sessions")
    session_list_parser.set_defaults(func=handle_errors(list_sessions))

    # MARK: Model-based commands
    # File commands
    file_parser = subparsers.add_parser("file", help="File operations")
    file_subparsers = file_parser.add_subparsers(dest="action", help="File actions")

    # file list
    file_list_parser = file_subparsers.add_parser("list", help="List files")
    file_list_parser.add_argument(
        "--group-id", dest="group_id", type=int, help="Filter files by group ID"
    )
    file_list_parser.add_argument(
        "--data-provider-id",
        "--data-provider",
        "--dp-id",
        dest="dp_id",
        type=int,
        help="Filter files by data provider ID",
    )
    file_list_parser.add_argument(
        "--user-id", dest="user_id", type=int, help="Filter files by user ID"
    )
    file_list_parser.add_argument(
        "--parent-id", dest="parent_id", type=int, help="Filter files by parent ID"
    )
    file_list_parser.add_argument(
        "--file-type", dest="file_type", type=str, help="Filter files by type"
    )
    file_list_parser.add_argument("--page", type=int, default=1, help="Page number (default: 1)")
    file_list_parser.add_argument(
        "--per-page",
        dest="per_page",
        type=int,
        default=25,
        help="Number of files per page (5-1000, default: 25)",
    )
    file_list_parser.set_defaults(func=handle_errors(handle_file_list))

    # file show
    file_show_parser = file_subparsers.add_parser("show", help="Show file details")
    file_show_parser.add_argument("file", type=int, help="File ID")
    file_show_parser.set_defaults(func=handle_errors(handle_file_show))

    # file upload
    file_upload_parser = file_subparsers.add_parser("upload", help="Upload a file to CBRAIN")
    file_upload_parser.add_argument("file_path", help="Path to the file to upload")
    file_upload_parser.add_argument(
        "--data-provider-id",
        "--data-provider",
        "--dp-id",
        dest="data_provider",
        type=int,
        required=True,
        help="Destination data provider ID",
    )
    file_upload_parser.add_argument("--group-id", type=int, required=True, help="Group ID")

    file_upload_parser.set_defaults(func=handle_errors(handle_file_upload))

    # file copy
    file_copy_parser = file_subparsers.add_parser(
        "copy", help="Copy files to another data provider"
    )
    file_copy_parser.add_argument(
        "--file-id",
        dest="file_id",
        type=int,
        nargs="+",
        required=True,
        help="One or more file IDs to copy",
    )
    file_copy_parser.add_argument(
        "--data-provider-id",
        "--data-provider",
        "--dp-id",
        dest="dp_id",
        type=int,
        required=True,
        help="Destination data provider ID",
    )
    file_copy_parser.set_defaults(func=handle_errors(handle_file_copy))

    # file move
    file_move_parser = file_subparsers.add_parser(
        "move", help="Move files to another data provider"
    )
    file_move_parser.add_argument(
        "--file-id",
        dest="file_id",
        type=int,
        nargs="+",
        required=True,
        help="One or more file IDs to move",
    )
    file_move_parser.add_argument(
        "--data-provider-id",
        "--data-provider",
        "--dp-id",
        dest="dp_id",
        type=int,
        required=True,
        help="Destination data provider ID",
    )
    file_move_parser.set_defaults(func=handle_errors(handle_file_move))

    # file compress
    file_compress_parser = file_subparsers.add_parser("compress", help="Compress files with gzip")
    file_compress_parser.add_argument(
        "--file-id",
        dest="file_id",
        type=int,
        nargs="+",
        required=True,
        help="One or more file IDs to compress",
    )
    file_compress_parser.set_defaults(func=handle_errors(handle_file_compress))

    # file uncompress
    file_uncompress_parser = file_subparsers.add_parser("uncompress", help="Uncompress gzip files")
    file_uncompress_parser.add_argument(
        "--file-id",
        dest="file_id",
        type=int,
        nargs="+",
        required=True,
        help="One or more file IDs to uncompress",
    )
    file_uncompress_parser.set_defaults(func=handle_errors(handle_file_uncompress))

    # file delete
    file_delete_parser = file_subparsers.add_parser("delete", help="Delete a file")
    file_delete_parser.add_argument("file_id", type=int, help="ID of the file to delete")
    file_delete_parser.add_argument(
        "-y", "--yes", action="store_true", help="Skip confirmation prompt"
    )
    file_delete_parser.set_defaults(func=handle_errors(handle_file_delete))

    # Data provider commands (alias: dataprovider)
    data_provider_parser = subparsers.add_parser(
        "data-provider",
        aliases=["dataprovider"],
        help="Data provider operations",
    )
    data_provider_subparsers = data_provider_parser.add_subparsers(
        dest="action", help="Data provider actions"
    )

    # data-provider list
    data_provider_list_parser = data_provider_subparsers.add_parser(
        "list", help="List data providers"
    )
    data_provider_list_parser.set_defaults(func=handle_errors(handle_dataprovider_list))

    data_provider_list_parser.add_argument(
        "--page", type=int, default=1, help="Page number (default: 1)"
    )
    data_provider_list_parser.add_argument(
        "--per-page",
        type=int,
        default=25,
        help="Number of data providers per page (5-1000, default: 25)",
    )
    # data-provider show
    data_provider_show_parser = data_provider_subparsers.add_parser(
        "show", help="Show data provider details"
    )
    data_provider_show_parser.add_argument("id", type=int, help="Data provider ID")
    data_provider_show_parser.set_defaults(func=handle_errors(handle_dataprovider_show))

    # data-provider is-alive
    data_provider_is_alive_parser = data_provider_subparsers.add_parser(
        "is-alive", help="Check if a data provider is reachable"
    )
    data_provider_is_alive_parser.add_argument("id", type=int, help="Data provider ID")
    data_provider_is_alive_parser.set_defaults(func=handle_errors(handle_dataprovider_is_alive))

    # data-provider delete-unregistered-files
    data_provider_delete_unregistered_files_parser = data_provider_subparsers.add_parser(
        "delete-unregistered-files",
        help="Delete unregistered files from a data provider",
    )
    data_provider_delete_unregistered_files_parser.add_argument(
        "id", type=int, help="Data provider ID"
    )
    data_provider_delete_unregistered_files_parser.add_argument(
        "basenames", nargs="+", help="Exact names in the provider's current browse directory"
    )
    data_provider_delete_unregistered_files_parser.add_argument(
        "-y", "--yes", action="store_true", help="Skip confirmation prompt"
    )
    data_provider_delete_unregistered_files_parser.set_defaults(
        func=handle_errors(handle_dataprovider_delete_unregistered)
    )

    # Project commands
    project_parser = subparsers.add_parser("project", help="Project operations")
    project_subparsers = project_parser.add_subparsers(dest="action", help="Project actions")

    # project list
    project_list_parser = project_subparsers.add_parser("list", help="List projects")
    project_list_parser.set_defaults(func=handle_errors(handle_project_list))

    # project switch
    project_switch_parser = project_subparsers.add_parser("switch", help="Switch to a project")
    project_switch_parser.add_argument("group_id", help="Project/Group ID or 'all'")
    project_switch_parser.set_defaults(func=handle_errors(handle_project_switch))

    # project show
    project_show_parser = project_subparsers.add_parser(
        "show", help="Show current project or specific project by ID"
    )
    project_show_parser.add_argument(
        "project_id", type=int, nargs="?", help="Project ID to show (optional)"
    )
    project_show_parser.set_defaults(func=handle_errors(handle_project_show))

    # project unswitch
    project_unswitch_parser = project_subparsers.add_parser(
        "unswitch", help="Unswitch from current project"
    )
    project_unswitch_parser.set_defaults(func=handle_errors(handle_project_unswitch))

    # Tool commands
    tool_parser = subparsers.add_parser("tool", help="Tool operations")
    tool_subparsers = tool_parser.add_subparsers(dest="action", help="Tool actions")

    # tool show
    tool_show_parser = tool_subparsers.add_parser("show", help="Show tool details")
    tool_show_parser.add_argument("id", type=int, help="Tool ID")
    tool_show_parser.set_defaults(func=handle_errors(handle_tool_show))

    # tool list
    tool_list_parser = tool_subparsers.add_parser("list", help="List all tools")
    tool_list_parser.add_argument("--page", type=int, default=1, help="Page number (default: 1)")
    tool_list_parser.add_argument(
        "--per-page", type=int, default=25, help="Number of tools per page (5-1000, default: 25)"
    )
    tool_list_parser.set_defaults(func=handle_errors(handle_tool_list))

    ## MARK: tool-config commands
    tool_configs_parser = subparsers.add_parser("tool-config", help="Tool configuration operations")
    tool_configs_subparsers = tool_configs_parser.add_subparsers(
        dest="action", help="Tool configuration actions"
    )

    # tool-config list
    tool_configs_list_parser = tool_configs_subparsers.add_parser(
        "list", help="List all tool configurations"
    )
    tool_configs_list_parser.set_defaults(func=handle_errors(handle_tool_config_list))

    tool_configs_list_parser.add_argument(
        "--page", type=int, default=1, help="Page number (default: 1)"
    )
    tool_configs_list_parser.add_argument(
        "--per-page",
        type=int,
        default=25,
        help="Number of tool configurations per page (5-1000, default: 25)",
    )

    # tool-config show
    tool_configs_show_parser = tool_configs_subparsers.add_parser(
        "show", help="Show tool configuration details"
    )
    tool_configs_show_parser.add_argument("id", type=int, help="Tool configuration ID")
    tool_configs_show_parser.set_defaults(func=handle_errors(handle_tool_config_show))

    # tool-config boutiques-descriptor
    tool_configs_boutiques_parser = tool_configs_subparsers.add_parser(
        "boutiques-descriptor", help="Get Boutiques descriptor for a tool configuration"
    )
    tool_configs_boutiques_parser.add_argument("id", type=int, help="Tool configuration ID")
    tool_configs_boutiques_parser.set_defaults(
        func=handle_errors(handle_tool_config_boutiques_descriptor)
    )

    # Tag commands
    tag_parser = subparsers.add_parser("tag", help="Tag operations")
    tag_subparsers = tag_parser.add_subparsers(dest="action", help="Tag actions")

    # tag list
    tag_list_parser = tag_subparsers.add_parser("list", help="List tags")
    tag_list_parser.set_defaults(func=handle_errors(handle_tag_list))

    tag_list_parser.add_argument("--page", type=int, default=1, help="Page number (default: 1)")
    tag_list_parser.add_argument(
        "--per-page", type=int, default=25, help="Number of tags per page (5-1000, default: 25)"
    )

    # tag show
    tag_show_parser = tag_subparsers.add_parser("show", help="Show tag details")
    tag_show_parser.add_argument("id", type=int, help="Tag ID")
    tag_show_parser.set_defaults(func=handle_errors(handle_tag_show))

    # tag create
    tag_create_parser = tag_subparsers.add_parser("create", help="Create a new tag")
    tag_create_parser.add_argument("--name", type=str, required=True, help="Tag name")
    tag_create_parser.add_argument(
        "--user-id", dest="user_id", type=int, required=True, help="User ID"
    )
    tag_create_parser.add_argument(
        "--group-id", dest="group_id", type=int, required=True, help="Group ID"
    )
    tag_create_parser.set_defaults(func=handle_errors(handle_tag_create))

    # tag update
    tag_update_parser = tag_subparsers.add_parser("update", help="Update an existing tag")
    tag_update_parser.add_argument(
        "tag_id",
        type=int,
        help="Tag ID to update",
    )
    tag_update_parser.add_argument("--name", type=str, required=True, help="Tag name")
    tag_update_parser.add_argument(
        "--user-id", dest="user_id", type=int, required=True, help="User ID"
    )
    tag_update_parser.add_argument(
        "--group-id", dest="group_id", type=int, required=True, help="Group ID"
    )
    tag_update_parser.set_defaults(func=handle_errors(handle_tag_update))

    # tag delete
    tag_delete_parser = tag_subparsers.add_parser("delete", help="Delete a tag")
    tag_delete_parser.add_argument(
        "tag_id",
        type=int,
        help="Tag ID to delete",
    )
    tag_delete_parser.add_argument(
        "-y", "--yes", action="store_true", help="Skip confirmation prompt"
    )
    tag_delete_parser.set_defaults(func=handle_errors(handle_tag_delete))

    # Background activity commands
    background_parser = subparsers.add_parser("background", help="Background activity operations")
    background_subparsers = background_parser.add_subparsers(
        dest="action", help="Background activity actions"
    )

    # background list
    background_list_parser = background_subparsers.add_parser(
        "list", help="List background activities"
    )
    background_list_parser.set_defaults(func=handle_errors(handle_background_list))

    # background show
    background_show_parser = background_subparsers.add_parser(
        "show", help="Show background activity details"
    )
    background_show_parser.add_argument("id", type=int, help="Background activity ID")
    background_show_parser.set_defaults(func=handle_errors(handle_background_show))

    # Task commands
    task_parser = subparsers.add_parser("task", help="Task operations")
    task_subparsers = task_parser.add_subparsers(dest="action", help="Task actions")

    # task list
    task_list_parser = task_subparsers.add_parser("list", help="List tasks")
    task_list_parser.add_argument(
        "filter_name",
        nargs="?",
        type=lambda value: value.replace("-", "_"),
        choices=["bourreau_id"],
        metavar="bourreau-id",
        help="Filter by bourreau (execution server) ID",
    )
    task_list_parser.add_argument("--page", type=int, default=1, help="Page number (default: 1)")
    task_list_parser.add_argument(
        "--per-page",
        dest="per_page",
        type=int,
        default=25,
        help="Number of tasks per page (5-1000, default: 25)",
    )
    task_list_parser.add_argument(
        "bourreau_id",
        type=int,
        nargs="?",
        metavar="ID",
        help="Bourreau (execution server) ID; required with bourreau-id",
    )
    task_list_parser.set_defaults(func=handle_errors(handle_task_list))

    # task show
    task_show_parser = task_subparsers.add_parser("show", help="Show task details")
    task_show_parser.add_argument("task", type=int, help="Task ID")
    task_show_parser.set_defaults(func=handle_errors(handle_task_show))

    # task operation
    task_operation_parser = task_subparsers.add_parser(
        "operation", help="Run a bulk operation on tasks"
    )
    task_operation_parser.add_argument(
        "operation",
        choices=TASK_OPERATIONS,
        help="Operation to run (e.g. terminate, archive, hold, recover)",
    )
    task_operation_parser.add_argument(
        "--task-id",
        dest="task_id",
        type=int,
        nargs="+",
        help="One or more task IDs",
    )
    task_operation_parser.add_argument(
        "--batch-id",
        dest="batch_id",
        type=int,
        nargs="+",
        help="One or more batch IDs (expands to member tasks)",
    )
    task_operation_parser.add_argument(
        "--dup-bourreau-id",
        dest="dup_bourreau_id",
        type=int,
        help="Target bourreau ID for duplicate",
    )
    task_operation_parser.add_argument(
        "--archive-dp-id",
        dest="archive_dp_id",
        type=int,
        help="Data provider ID for archive_file",
    )
    task_operation_parser.add_argument(
        "--nozip",
        action="store_true",
        help="Archive without compression (admin only)",
    )
    task_operation_parser.set_defaults(func=handle_errors(handle_task_operation))

    # Remote resource commands (CBRAIN bourreaux / execution servers)
    remote_resource_parser = subparsers.add_parser(
        "remote-resource",
        help="Remote resource (bourreau / execution server) operations",
    )
    remote_resource_subparsers = remote_resource_parser.add_subparsers(
        dest="action", help="Remote resource actions"
    )

    # remote-resource list
    remote_resource_list_parser = remote_resource_subparsers.add_parser(
        "list", help="List remote resources"
    )
    remote_resource_list_parser.set_defaults(func=handle_errors(handle_remote_resource_list))

    # remote-resource show
    remote_resource_show_parser = remote_resource_subparsers.add_parser(
        "show", help="Show remote resource details"
    )
    remote_resource_show_parser.add_argument(
        "remote_resource",
        type=int,
        help="Remote resource (bourreau) ID",
    )
    remote_resource_show_parser.set_defaults(func=handle_errors(handle_remote_resource_show))

    command_parsers = {
        "file": file_parser,
        "data-provider": data_provider_parser,
        "project": project_parser,
        "tool": tool_parser,
        "tool-config": tool_configs_parser,
        "tag": tag_parser,
        "background": background_parser,
        "task": task_parser,
        "remote-resource": remote_resource_parser,
        "session": session_parser,
    }
    return parser, command_parsers


def main(argv=None):
    """
    The function that controls the CBRAIN CLI.

    Parameters
    ----------
    argv : list of str, optional
        Command-line arguments excluding the program name.

    Returns
    -------
    int or None
        Exit code when applicable.
    """
    parser, command_parsers = build_parser()
    args = parser.parse_args(argv)

    set_debug(getattr(args, "debug", False))
    explicit_session = getattr(args, "session", None)
    session_val = explicit_session
    if not session_val:
        _all = cbrain_config.load_credentials() or {}
        session_val = _all.get(cbrain_config.ACTIVE_SESSION_KEY) or None
    cli_utils.session_specified = bool(explicit_session)
    cli_utils.session_name = session_val or "default"

    if not args.command:
        parser.print_help()
        return

    if args.command == "dataprovider":
        args.command = "data-provider"

    if (args.command, getattr(args, "action", None)) in PAGINATABLE_ACTIONS:
        try:
            pagination(args, {})
        except CliValidationError as e:
            report_error(args, str(e), [f"Error: {e}"])
            return 1

    # Handle session commands (no authentication needed for login, logout, version, and whoami).
    if args.command == "login":
        return handle_errors(create_session)(args)
    elif args.command == "logout":
        return handle_errors(logout_session)(args)
    elif args.command == "version":
        return handle_errors(version_info)(args)
    elif args.command == "whoami":
        return handle_errors(whoami_user)(args)
    elif args.command == "switch_session":
        return handle_errors(switch_session)(args)
    elif args.command == "session":
        if not getattr(args, "action", None):
            command_parsers["session"].print_help()
            return 1
        return args.func(args)

    # All other commands require authentication.
    if not is_authenticated(args):
        return 1

    # Handle authenticated commands.
    if args.command in [
        "file",
        "data-provider",
        "project",
        "tool",
        "tool-config",
        "tag",
        "background",
        "task",
        "remote-resource",
    ]:
        if not hasattr(args, "action") or not args.action:
            # Show help for the specific model command.
            command_parsers[args.command].print_help()
            return 1
        else:
            # Execute the function associated with the command.
            return args.func(args)

    # If we get here, something went wrong.
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())

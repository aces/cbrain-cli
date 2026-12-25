from cbrain_cli.cli_utils import display_value, dynamic_table_print, json_printer, output_json


def print_tool_configs_list(tool_configs, args):
    """
    Pretty print a list of tool configurations.
    """
    if output_json(args, tool_configs):
        return

    if tool_configs is None:
        return

    if not tool_configs:
        print("No tool configurations found.")
        return
    # Prepare data for better display.
    formatted_configs = [
        {
            "id": config.get("id", ""),
            "version_name": config.get("version_name", ""),
            "tool_id": config.get("tool_id", ""),
            "bourreau_id": config.get("bourreau_id", ""),
            "group_id": config.get("group_id", ""),
            "ncpus": config.get("ncpus", "1"),
            "description": config.get("description", ""),
        }
        for config in tool_configs
    ]

    dynamic_table_print(
        formatted_configs,
        ["id", "version_name", "tool_id", "bourreau_id", "group_id", "ncpus", "description"],
        ["ID", "Version", "Tool ID", "Bourreau", "Group", "CPUs", "Description"],
        wrap_columns=["description"],
        max_column_widths={
            "id": 8,
            "version_name": 12,
            "tool_id": 8,
            "bourreau_id": 10,
            "group_id": 6,
            "ncpus": 4,
        },
        indent_wrapped=True,
        max_row_lines=3,
        preserve_blank_lines=False,
    )

    print("-" * 85)
    print(f"Total: {len(tool_configs)} configuration(s)")


def print_tool_config_details(tool_config, args):
    """
    Pretty print the details of a tool configuration.
    """
    if output_json(args, tool_config):
        return

    if tool_config is None:
        return

    if not tool_config:
        print("No tool configuration found.")
        return

    print(
        f"id: {display_value(tool_config, 'id')}\n"
        f"version_name: {display_value(tool_config, 'version_name')}\n"
        f"tool_id: {display_value(tool_config, 'tool_id')}\n"
        f"bourreau_id: {display_value(tool_config, 'bourreau_id')}\n"
        f"group_id: {display_value(tool_config, 'group_id')}\n"
        f"ncpus: {display_value(tool_config, 'ncpus')}"
    )

    if tool_config.get("description"):
        print(f"description: {tool_config.get('description')}")


def print_boutiques_descriptor(boutiques_descriptor, args):
    """
    Pretty print the Boutiques descriptor for a tool configuration.
    """
    if boutiques_descriptor is None:
        return

    if not boutiques_descriptor:
        print("No Boutiques descriptor found.")
        return

    if output_json(args, boutiques_descriptor):
        return
    json_printer(boutiques_descriptor)

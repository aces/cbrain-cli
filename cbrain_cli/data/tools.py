from cbrain_cli import endpoints
from cbrain_cli.cli_utils import (
    CbrainClient,
    CliApiError,
    CliValidationError,
    pagination,
)


def list_tools(args):
    """
    Get paginated list of tools from CBRAIN.
    """
    params = pagination(args, {})
    return CbrainClient.from_credentials().get(endpoints.TOOLS, params=params)


def show_tool(args):
    """
    Get detailed information about a specific tool from CBRAIN.

    Searches paginated ``GET /tools`` results because ``GET /tools/{id}``
    returns 204 No Content on this API. Stops when a page adds no new tool
    IDs, since the server may ignore ``page`` and return every tool each time.
    """
    tool_id = getattr(args, "id", None)
    if not tool_id:
        raise CliValidationError("Tool ID is required", field="id")

    per_page = 20
    page = 1
    seen_ids = set()
    while True:
        tools_page = CbrainClient.from_credentials().get(
            endpoints.TOOLS,
            params={"page": str(page), "per_page": str(per_page)},
        )
        if not tools_page or not isinstance(tools_page, list):
            break
        for tool in tools_page:
            if str(tool.get("id")) == str(tool_id):
                return tool
        page_ids = {str(tool.get("id")) for tool in tools_page}
        if len(tools_page) < per_page or page_ids.issubset(seen_ids):
            break
        seen_ids.update(page_ids)
        page += 1

    raise CliApiError(f"Tool with ID {tool_id} not found")

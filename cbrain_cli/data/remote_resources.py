from cbrain_cli import endpoints
from cbrain_cli.cli_utils import CbrainClient, CliApiError, CliValidationError


def list_remote_resources(args):
    """
    Get list of all remote resources (bourreaux/execution servers) from CBRAIN.

    Parameters
    ----------
    args : argparse.Namespace
        Command line arguments, including the --json flag

    Returns
    -------
    list
        List of remote resource dictionaries
    """
    return CbrainClient.from_credentials().get(endpoints.BOURREAUX)


def show_remote_resource(args):
    """
    Get detailed information about a specific remote resource from CBRAIN.

    Parameters
    ----------
    args : argparse.Namespace
        Command line arguments, including the remote_resource argument with resource_id

    Returns
    -------
    dict
        Remote resource details
    """
    resource_id = getattr(args, "remote_resource", None)
    if not resource_id:
        raise CliValidationError("Remote resource ID is required", field="remote_resource")
    data = CbrainClient.from_credentials().get(endpoints.bourreau(resource_id))
    if data.get("error"):
        raise CliApiError(data.get("error"))
    return data

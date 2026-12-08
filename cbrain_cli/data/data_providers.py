from cbrain_cli.cli_utils import (
    CbrainClient,
    CliApiError,
    CliValidationError,
    pagination,
)


def show_data_provider(args):
    """
    Get data provider details for the specified data provider ID.

    Parameters
    ----------
    args : argparse.Namespace
        Command line arguments, including the id argument

    Returns
    -------
    dict
        Data provider details
    """
    # Get the data provider ID from the --id argument.
    data_provider_id = getattr(args, "id", None)
    if data_provider_id is None:
        raise CliValidationError("Data provider ID is required", field="id")
    data = CbrainClient.from_credentials().get(f"/data_providers/{data_provider_id}")
    if data.get("error"):
        raise CliApiError(data.get("error"))
    return data


def list_data_providers(args):
    """
    Get list of all data providers from CBRAIN.

    Parameters
    ----------
    args : argparse.Namespace
        Command line arguments, including the --json flag

    Returns
    -------
    list
        List of data provider dictionaries
    """
    params = pagination(args, {})
    return CbrainClient.from_credentials().get("/data_providers", params=params)


def is_alive(args):
    """
    Check if a data provider is alive.

    Parameters
    ----------
    args : argparse.Namespace
        Command line arguments, including the id argument
    """
    data_provider_id = getattr(args, "id", None)
    if not data_provider_id:
        raise CliValidationError("Data provider ID is required", field="id")
    return CbrainClient.from_credentials().get(f"/data_providers/{data_provider_id}/is_alive")


def delete_unregistered_files(args):
    """
    Delete unregistered files from a data provider.

    Parameters
    ----------
    args : argparse.Namespace
        Command line arguments, including the provider ID and file basenames
    """
    data_provider_id = getattr(args, "id", None)
    if not data_provider_id:
        raise CliValidationError("Data provider ID is required", field="id")
    names = getattr(args, "basenames", None)
    if not names or any(
        not name.strip() or name in (".", "..") or "/" in name or "\\" in name for name in names
    ):
        raise CliValidationError(
            "Specify one or more file basenames without paths", field="basenames"
        )

    # The server's delete endpoint also accepts registered files. Refuse any
    # selection that the refreshed provider listing cannot identify as unregistered.
    client = CbrainClient.from_credentials()
    path = f"/data_providers/{data_provider_id}"
    files = client.get(f"{path}/browse", params={"refresh": "1"})
    if not isinstance(files, list):
        raise CliApiError("Could not verify the provider's file listing")
    entries = {item["name"]: item for item in files}
    unavailable = [
        name for name in names if name not in entries or entries[name].get("userfile_id")
    ]
    if unavailable:
        raise CliValidationError(
            f"Files are missing or registered: {', '.join(unavailable)}", field="basenames"
        )

    data, _ = client.send("POST", f"{path}/delete", payload={"basenames": names})
    return data

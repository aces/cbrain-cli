import datetime
import getpass
import os
import sys
import urllib.error

from cbrain_cli import cli_utils, endpoints
from cbrain_cli import config as cbrain_config
from cbrain_cli.cli_utils import (
    CbrainClient,
    CliApiError,
    CliValidationError,
    handle_connection_error,
    report_error,
)
from cbrain_cli.config import (
    ACTIVE_SESSION_KEY,
    DEFAULT_BASE_URL,
    get_named_sessions,
    is_flat_credentials,
    resolve_session_credentials,
)


def _json_mode(args):
    """Return True with --json or --jsonl."""
    return getattr(args, "json", False) or getattr(args, "jsonl", False)


def _prompt(args, text):
    """Ask for a login value, keeping the prompt off stdout in JSON modes."""
    if _json_mode(args):
        print(text, end="", file=sys.stderr, flush=True)
        return input()
    return input(text)


# MARK: Switch Session


def switch_session(args):
    """Switch the default session used by bare commands."""
    target = getattr(args, "session_target", None)
    if not target:
        report_error(args, "Usage: cbrain switch_session <session_name>")
        return 1

    if not cbrain_config.CREDENTIALS_FILE.exists():
        report_error(args, "No saved sessions. Use 'cbrain login' to create one.")
        return 1

    all_creds = cbrain_config.load_credentials()
    if all_creds is None:
        message = f"credentials file is corrupted ({cbrain_config.CREDENTIALS_FILE})."
        report_error(args, message, [f"Error: {message}"])
        return 1

    sessions = get_named_sessions(all_creds)
    if target not in sessions:
        available = ", ".join(sessions) or "(none)"
        report_error(args, f"Session '{target}' not found. Available sessions: {available}")
        return 1

    # Promote flat file to named map so _active_session can live alongside entries.
    if is_flat_credentials(all_creds):
        all_creds = {ACTIVE_SESSION_KEY: target, "default": sessions["default"]}
    else:
        all_creds[ACTIVE_SESSION_KEY] = target

    cbrain_config.save_credentials(all_creds)
    print(f"Switched to session '{target}'. All future commands will use this session.")
    return 0


# MARK: List Sessions


def list_sessions(args):
    """List all saved sessions, marking the currently active one with '*'."""
    if not cbrain_config.CREDENTIALS_FILE.exists():
        print("No saved sessions. Use 'cbrain login' to create one.")
        return 0

    all_creds = cbrain_config.load_credentials()
    if all_creds is None:
        message = f"credentials file is corrupted ({cbrain_config.CREDENTIALS_FILE})."
        report_error(args, message, [f"Error: {message}"])
        return 1

    active = (
        all_creds.get(ACTIVE_SESSION_KEY, "default")
        if not is_flat_credentials(all_creds)
        else "default"
    )
    sessions = get_named_sessions(all_creds)

    if not sessions:
        print("No saved sessions. Use 'cbrain login' to create one.")
        return 0

    print(f"{'#':<4} {'SESSION':<20} {'USERNAME':<16} {'USER ID':<10} {'SERVER':<35} {'TIMESTAMP'}")
    print("-" * 90)
    for idx, (name, c) in enumerate(sessions.items(), start=1):
        marker = "*" if name == active else " "
        print(
            f"{marker}{idx:<3} {name:<20} {c.get('username', '(unknown)'):<16} "
            f"{c.get('user_id', 'N/A')!s:<10} {c.get('cbrain_url', 'N/A'):<35} "
            f"{c.get('timestamp', 'N/A')}"
        )

    print(f"\nActive session: {active}  (* = active)")
    return 0


# MARK: Create Session.
def create_session(args):
    """
    Create a new CBRAIN session by logging in and saving credentials.

    Parameters
    ----------
    args : argparse.Namespace
        Parsed command-line arguments (unused; login is interactive).

    Returns
    -------
    int
        Exit code (0 on success, 1 on failure).
    """
    target_session = getattr(args, "session", None) or (
        cli_utils.session_name if cli_utils.session_specified else "default"
    )

    if cbrain_config.CREDENTIALS_FILE.exists():
        all_creds = cbrain_config.load_credentials()
        if all_creds:
            named = get_named_sessions(all_creds)
            if target_session in named:
                existing = named[target_session]
            elif is_flat_credentials(all_creds) and target_session == "default":
                existing = resolve_session_credentials(all_creds)
            else:
                existing = {}
            if existing.get("api_token") and existing.get("cbrain_url"):
                # File alone is not enough, probe server to detect expired tokens.
                try:
                    CbrainClient(
                        existing["cbrain_url"],
                        existing.get("api_token"),
                        existing.get("user_id"),
                    ).get(endpoints.SESSION)
                except CliApiError as e:
                    if e.status == 401:
                        print(
                            "Saved session expired. Please log in again.",
                            file=sys.stderr if _json_mode(args) else None,
                        )
                    else:
                        message = f"Server returned HTTP {e.status} during session check."
                        if e.status >= 500:
                            hint = "The server may be temporarily unavailable. Try again later."
                        else:
                            hint = "Use 'cbrain logout' to reset local credentials."
                        report_error(args, message, [message, hint], e.status)
                        return 1
                except urllib.error.URLError:
                    message = f"Cannot reach CBRAIN server at {existing['cbrain_url']}."
                    hint = "Check your connection. Use 'cbrain logout' to reset local credentials."
                    report_error(args, message, [message, hint])
                    return 1
                else:
                    label = f" to session '{target_session}'" if target_session != "default" else ""
                    report_error(args, f"Already logged in{label}. Use 'cbrain logout' to logout.")
                    return 1

    cbrain_url = getattr(args, "server", None)
    if cbrain_url is None:
        cbrain_url = (
            _prompt(args, "Enter CBRAIN server base URL [default: localhost:3000]: ").strip()
            or DEFAULT_BASE_URL
        )
    else:
        cbrain_url = str(cbrain_url).strip()
        if not cbrain_url:
            raise CliValidationError("Server URL is required", field="server")

    username = getattr(args, "username", None)
    if username is None:
        username = _prompt(args, "Enter CBRAIN username: ").strip()
    else:
        username = str(username).strip()
    if not username:
        raise CliValidationError("Username is required", field="username")

    password = getattr(args, "password", None)
    if password is None and "CBRAIN_PASSWORD" in os.environ:
        password = os.environ["CBRAIN_PASSWORD"]
    if password is None:
        password = getpass.getpass("Enter CBRAIN password: ")
    if not password:
        raise CliValidationError("Password is required", field="password")

    try:
        response_data = CbrainClient(cbrain_url).post_form(
            endpoints.SESSION, {"login": username, "password": password}
        )
    except CliApiError as e:
        if e.status == 401:
            message = "Login failed. Check username and password."
            report_error(
                args,
                message,
                ["Authentication error (401): Unauthorized", f"Error: {message}"],
                e.status,
            )
            return 1
        raise
    except urllib.error.URLError as e:
        handle_connection_error(e, server_url=cbrain_url, args=args)
        return 1

    cbrain_api_token = response_data.get("cbrain_api_token")
    cbrain_user_id = response_data.get("user_id")

    if not cbrain_api_token:
        report_error(args, "Login failed: No API token received")
        return 1

    credentials = {
        "cbrain_url": cbrain_url,
        "api_token": cbrain_api_token,
        "user_id": cbrain_user_id,
        "username": username,
        "timestamp": datetime.datetime.now().isoformat(),
    }

    # Named sessions → nested map; bare login keeps flat file (main-compatible).
    if target_session != "default" or cli_utils.session_specified:
        on_disk = cbrain_config.load_credentials() or {}
        if is_flat_credentials(on_disk):
            on_disk = {"default": {k: v for k, v in on_disk.items() if k != ACTIVE_SESSION_KEY}}
        on_disk[target_session] = credentials
        on_disk[ACTIVE_SESSION_KEY] = target_session
        cbrain_config.save_credentials(on_disk)
        print(
            f"Connection successful, API token saved in {cbrain_config.CREDENTIALS_FILE} "
            f"for session '{target_session}'"
        )
    else:
        cbrain_config.save_credentials(credentials)
        print(f"Connection successful, API token saved in {cbrain_config.CREDENTIALS_FILE}")
    return 0


# MARK: Logout


def logout_session(args):
    """
    Logout from CBRAIN.

    Without ``--session``: logout all sessions (or the single flat session).
    With ``--session <name>``: logout only that session.
    """
    if not cbrain_config.CREDENTIALS_FILE.exists():
        print("Not logged in. Use 'cbrain login' to login first.")
        return 0

    all_creds = cbrain_config.load_credentials()
    if all_creds is None:
        print("Invalid credentials file. Removing local session.")
        cbrain_config.CREDENTIALS_FILE.unlink(missing_ok=True)
        print(f"Local session removed from {cbrain_config.CREDENTIALS_FILE}")
        return 0

    sessions = get_named_sessions(all_creds)
    flat = is_flat_credentials(all_creds)

    target = getattr(args, "session", None) or (
        cli_utils.session_name if cli_utils.session_specified else None
    )
    if target:
        sessions_to_logout = [target]
    else:
        sessions_to_logout = list(sessions)

    if not sessions_to_logout:
        print("Not logged in. Use 'cbrain login' to login first.")
        return 0

    for s_name in sessions_to_logout:
        creds = sessions.get(s_name, {})
        s_url, s_token = creds.get("cbrain_url"), creds.get("api_token")

        if not s_url or not s_token:
            if s_name in sessions:
                print(f"Invalid credentials for session '{s_name}'. Removing local session.")
                if flat:
                    cbrain_config.CREDENTIALS_FILE.unlink(missing_ok=True)
                    print(f"Local session removed from {cbrain_config.CREDENTIALS_FILE}")
                    return 0
                all_creds.pop(s_name, None)
            elif target:
                print(f"Not logged in to session '{s_name}'.")
            elif len(sessions_to_logout) == 1:
                print("Not logged in. Use 'cbrain login' to login first.")
                if flat:
                    cbrain_config.CREDENTIALS_FILE.unlink(missing_ok=True)
                    print(f"Local session removed from {cbrain_config.CREDENTIALS_FILE}")
                    return 0
            continue

        display_name = creds.get("username", s_name)
        try:
            _, status = CbrainClient(s_url, s_token, creds.get("user_id")).send(
                "DELETE", endpoints.SESSION
            )
            if status == 200:
                if flat or not target and len(sessions_to_logout) == 1:
                    print("Successfully logged out from CBRAIN server.")
                else:
                    print(f"Successfully logged out from CBRAIN server as {display_name}.")
            else:
                print(f"Logout failed for session '{s_name}'." if not flat else "Logout failed")
        except CliApiError as e:
            if e.status == 401:
                print(
                    "Session already expired on server."
                    if flat
                    else f"Session '{s_name}' already expired on server."
                )
            else:
                print(
                    f"Logout request failed: HTTP {e.status}"
                    if flat
                    else f"Logout request failed for '{s_name}': HTTP {e.status}"
                )
        except urllib.error.URLError as e:
            print(
                f"Network error during logout: {e}"
                if flat
                else f"Network error during logout for '{s_name}': {e}"
            )

        if flat:
            if cbrain_config.CREDENTIALS_FILE.exists():
                cbrain_config.CREDENTIALS_FILE.unlink()
                print(f"Local session removed from {cbrain_config.CREDENTIALS_FILE}")
            return 0

        all_creds.pop(s_name, None)
        print(f"Local session '{s_name}' removed from {cbrain_config.CREDENTIALS_FILE}.")

    if not flat:
        remaining = get_named_sessions(all_creds)
        if not remaining:
            cbrain_config.CREDENTIALS_FILE.unlink(missing_ok=True)
        else:
            if all_creds.get(ACTIVE_SESSION_KEY) not in remaining:
                all_creds[ACTIVE_SESSION_KEY] = next(iter(remaining))
            cbrain_config.save_credentials(all_creds)
    return 0

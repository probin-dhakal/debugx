"""Global constants used throughout debugx.

Centralising constants keeps behaviour consistent across collectors,
outputs, and the CLI, and makes the security-sensitive values (like the
mask token and secret key patterns) easy to audit in one place.
"""

from __future__ import annotations

#: Package / distribution name as published on PyPI.
PACKAGE_NAME = "debugx"

#: Default file names written by ``capture()`` when no output_directory
#: override is supplied.
DEFAULT_OUTPUT_BASENAME = "debug_report"

#: Default directory reports are written to.
DEFAULT_OUTPUT_DIRECTORY = "."

#: All output formats debugx knows how to render.
SUPPORTED_OUTPUT_FORMATS = ("html", "json", "markdown")

#: Aliases accepted from the CLI / API mapped to their canonical name.
OUTPUT_FORMAT_ALIASES = {
    "html": "html",
    "htm": "html",
    "json": "json",
    "md": "markdown",
    "markdown": "markdown",
}

#: String used to replace any value considered sensitive.
MASK_TOKEN = "********"  # noqa: S105 - this is a redaction marker, not a secret

#: Maximum time (seconds) an individual collector is allowed to run before
#: it is abandoned and recorded as a timeout error.
COLLECTOR_TIMEOUT_SECONDS = 5.0

#: Maximum time (seconds) a single plugin is allowed to run by default.
DEFAULT_PLUGIN_TIMEOUT_SECONDS = 5.0

#: Default plugin priority (lower numbers execute first).
DEFAULT_PLUGIN_PRIORITY = 100

#: Target overall snapshot budget. Collectors run concurrently so the
#: wall-clock time for a full capture should normally stay under this.
TARGET_CAPTURE_SECONDS = 2.0

#: Entry point group third-party packages should register plugins under,
#: e.g. in ``pyproject.toml``:
#: ``[project.entry-points."debugx.plugins"]``
PLUGIN_ENTRY_POINT_GROUP = "debugx.plugins"

#: Number of trailing log lines collected per log file by the logs collector.
LOG_TAIL_LINES = 50

#: Maximum number of bytes read from any single log file (safety cap).
LOG_MAX_BYTES = 1_000_000

#: Common log file locations searched relative to the project root.
LOG_SEARCH_GLOBS = (
    "*.log",
    "logs/*.log",
    "log/*.log",
    "var/log/*.log",
)

#: Well-known local ports checked by the ports collector, keyed by the
#: service commonly found on them. This is a bounded, offline, localhost-only
#: check -- never a network scan of remote hosts.
COMMON_PORTS = {
    22: "ssh",
    80: "http",
    443: "https",
    3000: "node/dev",
    3306: "mysql",
    5000: "flask/dev",
    5432: "postgresql",
    5672: "rabbitmq",
    6379: "redis",
    8000: "django/dev",
    8080: "http-alt",
    8443: "https-alt",
    9000: "generic",
    9092: "kafka",
    27017: "mongodb",
}

#: Hosts used purely to test outbound TCP reachability. No data beyond the
#: TCP handshake is ever sent -- this is a connectivity probe, not telemetry.
CONNECTIVITY_CHECK_TARGETS = (
    ("1.1.1.1", 53),
    ("8.8.8.8", 53),
)

#: Timeout (seconds) for the connectivity / DNS checks.
NETWORK_CHECK_TIMEOUT = 1.5

#: Keys considered sensitive by name (case-insensitive substring match).
SECRET_KEY_SUBSTRINGS = (
    "password",
    "passwd",
    "pwd",
    "secret",
    "token",
    "jwt",
    "cookie",
    "authorization",
    "auth",
    "private_key",
    "privatekey",
    "access_key",
    "accesskey",
    "api_key",
    "apikey",
    "client_secret",
    "clientsecret",
    "database_url",
    "connection_string",
    "conn_str",
    "aws_access_key_id",
    "aws_secret_access_key",
    "google_api_key",
    "openai_api_key",
    "anthropic_api_key",
    "gemini_api_key",
    "credential",
    "signature",
    "session",
    "ssn",
    "encryption_key",
)

#: Environment variable names that are always safe to show in full, even
#: though they might loosely match a secret substring (e.g. "session").
SECRET_KEY_ALLOWLIST = (
    "session_timeout",
    "token_type",
)

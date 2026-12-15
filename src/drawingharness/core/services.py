"""Access to external data: an HTTP transport and a file cache, both injectable.

Certificates are always verified. If Python's own store cannot verify a server, the
operating system's curl (which uses the system store) is tried instead.
"""
import hashlib
import json
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from drawingharness.core.errors import DataSourceError
from drawingharness.core.storage import read_json, write_json

TIMEOUT_S = 90


class HttpTransport:
    """GET a JSON document."""

    def get_json(self, url):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_S) as response:
                return json.load(response)
        except urllib.error.URLError as error:
            if "CERTIFICATE_VERIFY_FAILED" in str(error):
                return self._with_system_curl(url)
            raise DataSourceError(f"request failed: {error}") from error
        except (OSError, ValueError) as error:
            raise DataSourceError(f"request failed: {error}") from error

    def _with_system_curl(self, url):
        curl = shutil.which("curl", path=r"C:\Windows\System32") or shutil.which("curl")
        if not curl:
            raise DataSourceError("certificate cannot be verified and curl is not available")
        try:
            done = subprocess.run([curl, "--silent", "--show-error", "--fail", "--max-time", str(TIMEOUT_S), url],
                                  capture_output=True, timeout=TIMEOUT_S + 10, check=True)
            return json.loads(done.stdout.decode("utf-8"))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            raise DataSourceError(f"request failed: {error}") from error


class OfflineTransport:
    """Used in tests and offline runs: only cached data is available."""

    def get_json(self, url):
        raise DataSourceError("offline: the requested data is not in the cache")


class CachedSource:
    """Every answer is stored with its request, so runs are reproducible and traceable."""

    def __init__(self, directory, transport):
        self.directory = Path(directory)
        self.transport = transport

    def get_json(self, base_url, query):
        url = base_url + "?" + urllib.parse.urlencode(sorted(query.items()))
        path = self.directory / (hashlib.sha256(url.encode()).hexdigest()[:20] + ".json")
        if path.exists():
            return read_json(path)["response"]
        response = self.transport.get_json(url)
        write_json(path, {"request": url, "response": response})
        return response


class Services:
    """What a module may use to acquire data. Passed in by the pipeline."""

    def __init__(self, cache_directory, transport=None, project_directory=None):
        self.source = CachedSource(cache_directory, transport or HttpTransport())
        self.project_directory = Path(project_directory) if project_directory else None  # where the files the project hands over live

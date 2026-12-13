"""Exchange this release job's GitHub OIDC credential for PyPI publication."""

import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request


def mint_token():
    """Keep the request credential and JWT in this process."""
    url = os.environ.pop("ACTIONS_ID_TOKEN_REQUEST_URL")
    credential = os.environ.pop("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
    issuer = urllib.parse.urlsplit(url)
    if issuer.scheme != "https" or not (issuer.hostname or "").endswith(
        ".actions.githubusercontent.com"
    ):
        raise ValueError("unrecognized GitHub Actions OIDC host")
    separator = "&" if issuer.query else "?"
    github_request = urllib.request.Request(
        f"{url}{separator}audience=pypi",
        headers={"Authorization": f"Bearer {credential}"},
    )
    with urllib.request.urlopen(github_request, timeout=60) as response:
        jwt = json.load(response)["value"]

    pypi_request = urllib.request.Request(
        "https://pypi.org/_/oidc/mint-token",
        data=json.dumps({"token": jwt}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(pypi_request, timeout=60) as response:
        token = json.load(response)["token"]
    if not isinstance(token, str) or not token:
        raise ValueError("empty PyPI upload token")
    return token


def main():
    """Upload exactly the wheel and sdist produced by the build job."""
    dist = Path("dist")
    wheels = sorted(dist.glob("*.whl"))
    sdists = sorted(dist.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        raise SystemExit("Expected exactly one wheel and one source archive.")
    try:
        token = mint_token()
    except urllib.error.HTTPError as error:
        raise SystemExit(f"Trusted Publishing exchange failed (HTTP {error.code}).") from None
    except (KeyError, OSError, ValueError) as error:
        raise SystemExit(f"Trusted Publishing exchange failed ({type(error).__name__}).") from None

    env = dict(
        os.environ,
        TWINE_USERNAME="__token__",
        TWINE_PASSWORD=token,
        TWINE_REPOSITORY_URL="https://upload.pypi.org/legacy/",
    )
    subprocess.run(
        [
            sys.executable, "-m", "twine", "upload", "--non-interactive",
            "--disable-progress-bar", str(wheels[0]), str(sdists[0]),
        ],
        env=env,
        check=True,
    )


if __name__ == "__main__":
    main()

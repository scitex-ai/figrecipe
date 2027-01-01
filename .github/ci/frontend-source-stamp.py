# stx-allow-file: STX-S001,STX-S003  (reason: build tool run by `npm run build` and CI, not a research script)
"""Bind the tracked editor bundle to the frontend source it was built from.

The built editor (``src/figrecipe/_django/static/figrecipe``) is tracked so a
source checkout -- an editable install, or a host that mounts this repository
-- serves a working editor without Node. The release workflow packages the
tracked bundle from the approved commit. Run ``npm run build`` and commit the
updated bundle whenever its frontend source changes.

``npm run build`` runs ``stamp`` as its ``postbuild`` step: it writes the SHA-256 of the frontend
source inputs next to the bundle. ``check`` (and the test suite) recompute it
and refuse a bundle whose source has moved on.
"""

import argparse
import hashlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FRONTEND = REPO / "src/figrecipe/_django/frontend"
BUNDLE = REPO / "src/figrecipe/_django/static/figrecipe"
STAMP = ".source-sha256"
# Everything the production build reads from this tree. The figrecipe version
# is left out on purpose: it only labels the header badge, and including it
# would demand a rebuild for every version bump.
INPUTS = (
    "src",
    "index.html",
    "package.json",
    "package-lock.json",
    "vite.config.ts",
    "offline-assets.mjs",
    "build-version.ts",
    "tsconfig*.json",
)


def source_files(frontend):
    """Return the sorted source inputs of the production build."""
    files = set()
    for pattern in INPUTS:
        for path in frontend.glob(pattern):
            if path.is_dir():
                files.update(p for p in path.rglob("*") if p.is_file())
            elif path.is_file():
                files.add(path)
    return sorted(files, key=lambda p: p.relative_to(frontend).as_posix())


def fingerprint(frontend):
    """SHA-256 over each input's relative path and bytes."""
    digest = hashlib.sha256()
    for path in source_files(frontend):
        digest.update(path.relative_to(frontend).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).hexdigest().encode() + b"\n")
    return digest.hexdigest()


def stamp(frontend=FRONTEND, bundle=BUNDLE):
    (bundle / STAMP).write_text(fingerprint(frontend) + "\n")


def check(frontend=FRONTEND, bundle=BUNDLE):
    """Return an error message when the bundle was not built from this source."""
    path = bundle / STAMP
    if not path.is_file():
        return f"{path} is missing"
    if path.read_text().strip() != fingerprint(frontend):
        return (
            f"{bundle} was not built from the current frontend source; run "
            f"`npm run build` in {frontend} and commit the bundle"
        )
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=["stamp", "check"])
    args = parser.parse_args()
    if args.mode == "stamp":
        stamp()
        return 0
    error = check()
    if error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Download CWRU recordings and check that every file is exactly as expected."""

import hashlib
from pathlib import Path

import requests

# Mendeley Data refuses programs that do not give their own name.
PROGRAM_NAME = "motor-fault-project"


def sha256_of(path: Path) -> str:
    """Return a file's SHA-256 fingerprint. Changing one byte changes it completely."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download_recording(url: str, sha256: str, destination: Path) -> bool:
    """Make sure a verified copy of the file is at destination.

    Returns True if it was downloaded, or False if a good copy was already there.
    """
    if destination.exists() and sha256_of(destination) == sha256:
        return False

    destination.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, headers={"User-Agent": PROGRAM_NAME}, timeout=60)
    response.raise_for_status()

    # Write to a temporary name first, so a bad file never takes the real name.
    partial = destination.with_suffix(".part")
    partial.write_bytes(response.content)
    if sha256_of(partial) != sha256:
        partial.unlink()
        raise ValueError(f"{url} does not match the fingerprint in manifest.csv.")
    partial.replace(destination)
    return True

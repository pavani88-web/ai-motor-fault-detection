"""Check download behaviour without using the internet."""

import hashlib

import pytest

from motor_fault import download

GOOD = b"vibration data"
GOOD_HASH = hashlib.sha256(GOOD).hexdigest()


class FakeResponse:
    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        pass


@pytest.fixture
def serve(monkeypatch):
    """Replace the real download with fixed content, and count the calls."""
    calls = []

    def start(content):
        def fake_get(url, headers, timeout):
            calls.append(url)
            return FakeResponse(content)

        monkeypatch.setattr(download.requests, "get", fake_get)
        return calls

    return start


def test_good_file_is_downloaded_once(tmp_path, serve):
    calls = serve(GOOD)
    path = tmp_path / "raw" / "1.mat"
    assert download.download_recording("url", GOOD_HASH, path) is True
    assert download.download_recording("url", GOOD_HASH, path) is False
    assert path.read_bytes() == GOOD
    assert len(calls) == 1


def test_damaged_download_is_rejected(tmp_path, serve):
    serve(b"half a file")
    with pytest.raises(ValueError, match="fingerprint"):
        download.download_recording("url", GOOD_HASH, tmp_path / "1.mat")
    assert list(tmp_path.iterdir()) == []


def test_damaged_file_on_disk_is_replaced(tmp_path, serve):
    serve(GOOD)
    path = tmp_path / "1.mat"
    path.write_bytes(b"damaged")
    assert download.download_recording("url", GOOD_HASH, path) is True
    assert path.read_bytes() == GOOD

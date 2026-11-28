import hashlib
import io

import pytest

from neuroflight.biomedical.datasets import orthostat as ds


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def fake_opener(payloads):
    calls = []

    def opener(url, timeout):
        name = url.rsplit("/", 1)[-1]
        calls.append(name)
        return FakeResp(payloads[name])

    opener.calls = calls
    return opener


def test_download_requires_explicit_license_acceptance(tmp_path):
    with pytest.raises(PermissionError, match="accept_license"):
        ds.download(tmp_path)
    assert not any(tmp_path.iterdir())


def test_download_verifies_hashes_and_skips_valid(tmp_path, monkeypatch):
    payloads = {name: f"content of {name}".encode() for name in ds.SHA256}
    pinned = {n: hashlib.sha256(b).hexdigest() for n, b in payloads.items()}
    monkeypatch.setattr(ds, "SHA256", pinned)

    op = fake_opener(payloads)
    ds.download(tmp_path, accept_license=True, opener=op)
    assert len(op.calls) == len(pinned)
    assert all(ds.verify(tmp_path).values())

    op2 = fake_opener(payloads)
    ds.download(tmp_path, accept_license=True, opener=op2)
    assert op2.calls == []  # everything already valid


def test_download_rejects_corrupted_file(tmp_path, monkeypatch):
    monkeypatch.setattr(ds, "SHA256", {"subj01.csv": "0" * 64})
    op = fake_opener({"subj01.csv": b"tampered"})
    with pytest.raises(ds.DatasetIntegrityError):
        ds.download(tmp_path, accept_license=True, opener=op)
    assert not (tmp_path / "subj01.csv").exists()
    assert not list(tmp_path.glob("*.part"))


def test_download_retries_transient_errors(tmp_path, monkeypatch):
    body = b"ok"
    monkeypatch.setattr(ds, "SHA256", {"README.txt": hashlib.sha256(body).hexdigest()})
    attempts = []

    def flaky(url, timeout):
        attempts.append(url)
        if len(attempts) < 3:
            raise OSError("SSL: UNEXPECTED_EOF_WHILE_READING")
        return FakeResp(body)

    ds.download(tmp_path, accept_license=True, opener=flaky, backoff_s=0)
    assert len(attempts) == 3 and (tmp_path / "README.txt").read_bytes() == body


def test_download_gives_up_after_retries(tmp_path, monkeypatch):
    monkeypatch.setattr(ds, "SHA256", {"README.txt": "0" * 64})

    def broken(url, timeout):
        raise OSError("down")

    with pytest.raises(OSError):
        ds.download(tmp_path, accept_license=True, opener=broken, retries=2, backoff_s=0)
    assert not list(tmp_path.glob("*.part"))


def test_subject_lists():
    assert "05" not in ds.SUBJECTS and len(ds.SUBJECTS) == 9
    assert all(f"subj{s}.csv" in ds.SHA256 for s in ds.ALL_SUBJECTS)

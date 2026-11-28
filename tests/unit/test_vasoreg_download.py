import hashlib
import io

import pytest

from neuroflight.biomedical.datasets import _fetch
from neuroflight.biomedical.datasets import vasoreg as ds


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def build(payloads):
    sums = "".join(f"{hashlib.sha256(b).hexdigest()} {n}\n" for n, b in payloads.items())
    served = {ds.SUMS_FILE: sums.encode(), **payloads}
    calls = []

    def opener(url, timeout):
        name = url[len(ds.BASE_URL):]
        calls.append(name)
        return FakeResp(served[name])

    return sums, opener, calls


PAYLOADS = {
    "LICENSE.txt": b"cc-by",
    "Data_Description/GE-71_Files_Per_Subject.csv": b"ids",
    "Data/Labview/Converted/Head-up-tilt_Day2/s0030DB.hea": b"hdr",
    "Data/Labview/Converted/Head-up-tilt_Day2/s0030DB.dat": b"sig",
    "Data/Labview/Converted/Sit-to-stand/s0030DC.dat": b"sts",
    "Data/Pedar/x.dat": b"pedar",
}


def test_requires_license(tmp_path):
    with pytest.raises(PermissionError, match="CC BY 4.0"):
        ds.download(tmp_path)


def test_downloads_only_selected_subsets(tmp_path, monkeypatch):
    sums, opener, calls = build(PAYLOADS)
    monkeypatch.setattr(ds, "SUMS_SHA256", hashlib.sha256(sums.encode()).hexdigest())
    ds.download(tmp_path, accept_license=True, opener=opener)
    got = set(calls) - {ds.SUMS_FILE}
    assert got == {
        "LICENSE.txt",
        "Data_Description/GE-71_Files_Per_Subject.csv",
        "Data/Labview/Converted/Head-up-tilt_Day2/s0030DB.hea",
        "Data/Labview/Converted/Head-up-tilt_Day2/s0030DB.dat",
    }
    assert all(ds.verify(tmp_path).values())


def test_tampered_sums_file_rejected(tmp_path, monkeypatch):
    _, opener, _ = build(PAYLOADS)
    monkeypatch.setattr(ds, "SUMS_SHA256", "0" * 64)
    with pytest.raises(_fetch.DatasetIntegrityError):
        ds.download(tmp_path, accept_license=True, opener=opener)


def test_unknown_subset_rejected():
    with pytest.raises(ValueError, match="unknown subsets"):
        ds.select({}, ("mri",))


def test_verify_reports_missing(tmp_path, monkeypatch):
    sums, opener, _ = build(PAYLOADS)
    monkeypatch.setattr(ds, "SUMS_SHA256", hashlib.sha256(sums.encode()).hexdigest())
    ds.download(tmp_path, ("description",), accept_license=True, opener=opener)
    status = ds.verify(tmp_path, ("description", "tilt_day2"))
    assert status["LICENSE.txt"] is True
    assert status["Data/Labview/Converted/Head-up-tilt_Day2/s0030DB.dat"] is None

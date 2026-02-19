from __future__ import annotations

import shutil
import subprocess

import pytest

from satamanosturi.skopeo import Platform, skopeo_copy, skopeo_inspect

HAVE_SKOPEO = shutil.which("skopeo") is not None
pytestmark = pytest.mark.skipif(not HAVE_SKOPEO, reason="skopeo not installed")

# A small public image to test against
TEST_IMAGE = "docker://docker.io/library/alpine:3.20"


def test_inspect():
    result = skopeo_inspect(TEST_IMAGE)
    assert "Digest" in result
    assert result.get("Architecture") is not None


def test_inspect_specific_platform():
    result = skopeo_inspect(TEST_IMAGE, platform=Platform.parse("linux/arm64"))
    assert result["Architecture"] == "arm64"
    assert result["Os"] == "linux"


def test_inspect_raw():
    result = skopeo_inspect(TEST_IMAGE, raw=True)
    # Raw inspect returns the manifest, which has a mediaType
    assert "mediaType" in result or "schemaVersion" in result


def test_copy_to_dir(tmp_path):
    dest = tmp_path / "img"
    skopeo_copy(TEST_IMAGE, f"dir:{dest}")
    # dir transport writes a manifest.json and blobs
    assert (dest / "manifest.json").exists()


def test_copy_between_dirs(tmp_path):
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    # First copy from registry to a local dir
    skopeo_copy(TEST_IMAGE, f"dir:{src}")
    # Then copy between local dirs (no creds needed)
    skopeo_copy(f"dir:{src}", f"dir:{dst}")
    assert (dst / "manifest.json").exists()


def test_inspect_dir(tmp_path):
    dest = tmp_path / "img"
    skopeo_copy(TEST_IMAGE, f"dir:{dest}")
    result = skopeo_inspect(f"dir:{dest}")
    assert "Digest" in result


def test_copy_bad_image(tmp_path):
    with pytest.raises(subprocess.CalledProcessError):
        skopeo_copy("docker://docker.io/library/doesnotexist:nope", f"dir:{tmp_path / 'out'}")


def test_inspect_bad_image():
    with pytest.raises(subprocess.CalledProcessError):
        skopeo_inspect("docker://docker.io/library/doesnotexist:nope")

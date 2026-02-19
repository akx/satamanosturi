from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from satamanosturi.commands.copy_image import copy_image


def _make_ecr_image(digest, tags):
    return {
        "imageDigest": digest,
        "imageTags": tags,
        "imagePushedAt": "2024-01-01T00:00:00Z",
    }


SOURCE_DIGEST = "sha256:aaaa"
SOURCE_IMAGE = _make_ecr_image(SOURCE_DIGEST, ["v1.0", "latest"])
INSPECT_DATA = {
    "Digest": SOURCE_DIGEST,
    "RepoTags": ["v1.0", "latest"],
    "Labels": {"maintainer": "test"},
}


@patch("satamanosturi.commands.copy_image.skopeo_inspect", return_value=INSPECT_DATA)
@patch("satamanosturi.commands.copy_image.skopeo_copy")
@patch("satamanosturi.commands.copy_image.get_repo")
def test_copy_dry_run(mock_get_repo, mock_copy, mock_inspect):
    source_repo = MagicMock()
    source_repo.uri = "111.dkr.ecr.us-east-1.amazonaws.com/src"
    source_repo.get_credentials.return_value = ("AWS", "token123")
    source_repo.get_images.return_value = [SOURCE_IMAGE]

    dest_repo = MagicMock()
    dest_repo.uri = "222.dkr.ecr.us-east-1.amazonaws.com/dst"
    dest_repo.get_credentials.return_value = ("AWS", "token456")

    mock_get_repo.side_effect = lambda spec: {"ecr:src": source_repo, "ecr:dst": dest_repo}[spec]

    runner = CliRunner()
    result = runner.invoke(
        copy_image,
        [
            "--source-repo",
            "ecr:src",
            "--dest-repo",
            "ecr:dst",
            "--source-tag",
            "v1.0",
            "--add-tag",
            "v1.0",
            "--dry-run",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Would copy" in result.output
    mock_copy.assert_not_called()


@patch("satamanosturi.commands.copy_image.skopeo_inspect", return_value=INSPECT_DATA)
@patch("satamanosturi.commands.copy_image.skopeo_copy")
@patch("satamanosturi.commands.copy_image.get_repo")
def test_copy_with_push(mock_get_repo, mock_copy, mock_inspect):
    source_repo = MagicMock()
    source_repo.uri = "111.dkr.ecr.us-east-1.amazonaws.com/src"
    source_repo.get_credentials.return_value = ("AWS", "token123")
    source_repo.get_images.return_value = [SOURCE_IMAGE]

    dest_repo = MagicMock()
    dest_repo.uri = "222.dkr.ecr.us-east-1.amazonaws.com/dst"
    dest_repo.get_credentials.return_value = ("AWS", "token456")
    dest_repo.get_image.return_value = _make_ecr_image(SOURCE_DIGEST, ["v1.0"])

    mock_get_repo.side_effect = lambda spec: {"ecr:src": source_repo, "ecr:dst": dest_repo}[spec]

    runner = CliRunner()
    result = runner.invoke(
        copy_image,
        [
            "--source-repo",
            "ecr:src",
            "--dest-repo",
            "ecr:dst",
            "--source-tag",
            "v1.0",
            "--add-tag",
            "v1.0",
        ],
    )
    assert result.exit_code == 0, result.output
    mock_copy.assert_called_once_with(
        "docker://111.dkr.ecr.us-east-1.amazonaws.com/src:v1.0",
        "docker://222.dkr.ecr.us-east-1.amazonaws.com/dst:v1.0",
        src_creds=("AWS", "token123"),
        dest_creds=("AWS", "token456"),
    )
    dest_repo.get_image.assert_called_once_with("v1.0")


@patch("satamanosturi.commands.copy_image.skopeo_inspect", return_value=INSPECT_DATA)
@patch("satamanosturi.commands.copy_image.skopeo_copy")
@patch("satamanosturi.commands.copy_image.get_repo")
def test_copy_tags_from_source(mock_get_repo, mock_copy, mock_inspect):
    source_repo = MagicMock()
    source_repo.uri = "111.dkr.ecr.us-east-1.amazonaws.com/src"
    source_repo.get_credentials.return_value = ("AWS", "token123")
    source_repo.get_images.return_value = [SOURCE_IMAGE]

    dest_repo = MagicMock()
    dest_repo.uri = "222.dkr.ecr.us-east-1.amazonaws.com/dst"
    dest_repo.get_credentials.return_value = ("AWS", "token456")
    dest_repo.get_image.return_value = _make_ecr_image(SOURCE_DIGEST, ["v1.0"])

    mock_get_repo.side_effect = lambda spec: {"ecr:src": source_repo, "ecr:dst": dest_repo}[spec]

    runner = CliRunner()
    result = runner.invoke(
        copy_image,
        [
            "--source-repo",
            "ecr:src",
            "--dest-repo",
            "ecr:dst",
            "--source-tag",
            "v1.0",
            "--copy-tags",
            "--skip-tag",
            "latest",
        ],
    )
    assert result.exit_code == 0, result.output
    # Should copy v1.0 but not latest (skipped)
    assert mock_copy.call_count == 1
    call_args = mock_copy.call_args
    assert "v1.0" in call_args[0][1]


@patch("satamanosturi.commands.copy_image.skopeo_inspect", return_value=INSPECT_DATA)
@patch("satamanosturi.commands.copy_image.skopeo_copy")
@patch("satamanosturi.commands.copy_image.get_repo")
def test_digest_mismatch_warns(mock_get_repo, mock_copy, mock_inspect):
    source_repo = MagicMock()
    source_repo.uri = "111.dkr.ecr.us-east-1.amazonaws.com/src"
    source_repo.get_credentials.return_value = ("AWS", "token123")
    source_repo.get_images.return_value = [SOURCE_IMAGE]

    dest_repo = MagicMock()
    dest_repo.uri = "222.dkr.ecr.us-east-1.amazonaws.com/dst"
    dest_repo.get_credentials.return_value = ("AWS", "token456")
    dest_repo.get_image.return_value = _make_ecr_image("sha256:different", ["v1.0"])

    mock_get_repo.side_effect = lambda spec: {"ecr:src": source_repo, "ecr:dst": dest_repo}[spec]

    runner = CliRunner()
    result = runner.invoke(
        copy_image,
        [
            "--source-repo",
            "ecr:src",
            "--dest-repo",
            "ecr:dst",
            "--source-tag",
            "v1.0",
            "--add-tag",
            "v1.0",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "WARNING: Digest mismatch" in result.output


@patch("satamanosturi.commands.copy_image.skopeo_inspect", return_value=INSPECT_DATA)
@patch("satamanosturi.commands.copy_image.skopeo_copy")
@patch("satamanosturi.commands.copy_image.get_repo")
def test_no_image_found(mock_get_repo, mock_copy, mock_inspect):
    source_repo = MagicMock()
    source_repo.uri = "111.dkr.ecr.us-east-1.amazonaws.com/src"
    source_repo.get_credentials.return_value = ("AWS", "token123")
    source_repo.get_images.return_value = []

    dest_repo = MagicMock()
    mock_get_repo.side_effect = lambda spec: {"ecr:src": source_repo, "ecr:dst": dest_repo}[spec]

    runner = CliRunner()
    result = runner.invoke(
        copy_image,
        [
            "--source-repo",
            "ecr:src",
            "--dest-repo",
            "ecr:dst",
            "--source-tag",
            "v1.0",
            "--add-tag",
            "v1.0",
        ],
    )
    assert result.exit_code != 0
    assert "No image found" in result.output


@patch("satamanosturi.commands.copy_image.skopeo_inspect", return_value=INSPECT_DATA)
@patch("satamanosturi.commands.copy_image.skopeo_copy")
@patch("satamanosturi.commands.copy_image.get_repo")
def test_no_dest_tags(mock_get_repo, mock_copy, mock_inspect):
    source_repo = MagicMock()
    source_repo.uri = "111.dkr.ecr.us-east-1.amazonaws.com/src"
    source_repo.get_credentials.return_value = ("AWS", "token123")
    source_repo.get_images.return_value = [SOURCE_IMAGE]

    dest_repo = MagicMock()
    mock_get_repo.side_effect = lambda spec: {"ecr:src": source_repo, "ecr:dst": dest_repo}[spec]

    runner = CliRunner()
    result = runner.invoke(
        copy_image,
        [
            "--source-repo",
            "ecr:src",
            "--dest-repo",
            "ecr:dst",
            "--source-tag",
            "v1.0",
        ],
    )
    assert result.exit_code != 0
    assert "No destination tags" in result.output


@patch("satamanosturi.commands.copy_image.skopeo_inspect", return_value=INSPECT_DATA)
@patch("satamanosturi.commands.copy_image.skopeo_copy")
@patch("satamanosturi.commands.copy_image.get_repo")
def test_receipt_file(mock_get_repo, mock_copy, mock_inspect, tmp_path):
    source_repo = MagicMock()
    source_repo.uri = "111.dkr.ecr.us-east-1.amazonaws.com/src"
    source_repo.get_credentials.return_value = ("AWS", "token123")
    source_repo.get_images.return_value = [SOURCE_IMAGE]

    dest_repo = MagicMock()
    dest_repo.uri = "222.dkr.ecr.us-east-1.amazonaws.com/dst"
    dest_repo.get_credentials.return_value = ("AWS", "token456")
    dest_repo.get_image.return_value = _make_ecr_image(SOURCE_DIGEST, ["v1.0"])

    mock_get_repo.side_effect = lambda spec: {"ecr:src": source_repo, "ecr:dst": dest_repo}[spec]

    receipt_path = tmp_path / "receipt.json"
    runner = CliRunner()
    result = runner.invoke(
        copy_image,
        [
            "--source-repo",
            "ecr:src",
            "--dest-repo",
            "ecr:dst",
            "--source-tag",
            "v1.0",
            "--add-tag",
            "v1.0",
            "--receipt-file",
            str(receipt_path),
        ],
    )
    assert result.exit_code == 0, result.output
    receipt = json.loads(receipt_path.read_text())
    assert receipt["source"]["digest"] == SOURCE_DIGEST
    assert receipt["source"]["repository"] == "111.dkr.ecr.us-east-1.amazonaws.com/src"
    assert receipt["destination"]["repository"] == "222.dkr.ecr.us-east-1.amazonaws.com/dst"
    assert receipt["image"]["id"] == SOURCE_DIGEST
    assert receipt["image"]["labels"] == {"maintainer": "test"}
    assert receipt["image"]["tags"] == ["v1.0", "latest"]

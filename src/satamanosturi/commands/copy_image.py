from __future__ import annotations

import json

import click

from satamanosturi.images import find_latest_image_with_tag
from satamanosturi.repos import get_repo
from satamanosturi.skopeo import DEFAULT_PLATFORM, Platform, skopeo_copy, skopeo_inspect


@click.command()
@click.option(
    "--source-repo",
    "source_repo_spec",
    required=True,
)
@click.option(
    "--dest-repo",
    "dest_repo_spec",
    required=True,
)
@click.option(
    "--source-tag",
    "source_tag",
    required=True,
)
@click.option(
    "--copy-tags/--no-copy-tags",
    help="Copy all tags from the source image",
)
@click.option(
    "--skip-tag",
    "remove_dest_tags",
    multiple=True,
    help="Skip these source tags in the destination",
)
@click.option(
    "--add-tag",
    "additional_dest_tags",
    multiple=True,
    help="Tag the image with these tags in the destination",
)
@click.option(
    "--dry-run/--no-dry-run",
    default=False,
    help="Don't actually push the tagged images",
)
@click.option(
    "--confirm/--no-confirm",
    default=False,
    help="Confirm interactively before pushing",
)
@click.option(
    "--receipt-file",
    type=click.File("w"),
    help="Write a receipt JSON file with the details of the copied image",
)
@click.option(
    "--platform",
    "platform_str",
    default=str(DEFAULT_PLATFORM),
    envvar="DOCKER_DEFAULT_PLATFORM",
    help="Platform for image inspection (os/arch[/variant])",
)
def copy_image(
    *,
    source_repo_spec: str,
    dest_repo_spec: str,
    source_tag: str,
    copy_tags: bool = False,
    remove_dest_tags: list[str] = (),
    additional_dest_tags: list[str] = (),
    dry_run: bool = False,
    confirm: bool = False,
    receipt_file=None,
    platform_str: str,
):
    platform = Platform.parse(platform_str)
    source_repo = get_repo(source_repo_spec)
    dest_repo = get_repo(dest_repo_spec)
    src_creds = source_repo.get_credentials()
    images = source_repo.get_images()
    source_image = find_latest_image_with_tag(images, tag=source_tag)
    if not source_image:
        raise click.ClickException(f"No image found with tag {source_tag} from {images!r}")

    dest_tags = set(additional_dest_tags)
    if copy_tags:
        dest_tags.update(source_image["imageTags"])
    for tag_to_remove in remove_dest_tags:
        dest_tags.discard(tag_to_remove)

    if not dest_tags:
        raise click.ClickException("No destination tags specified.")

    source_digest = source_image["imageDigest"]
    source_ref = f"docker://{source_repo.uri}:{source_tag}"

    inspect_data = skopeo_inspect(source_ref, creds=src_creds, platform=platform)
    print(f"Source digest: {source_digest}")
    print(f"Labels:        {inspect_data.get('Labels', {})}")

    if confirm and not click.confirm("Continue?"):
        raise click.ClickException("Aborted.")

    dest_creds = dest_repo.get_credentials()

    for tag in dest_tags:
        dest_ref = f"docker://{dest_repo.uri}:{tag}"
        if dry_run:
            print(f"Would copy {source_ref} -> {dest_ref}")
            continue
        skopeo_copy(source_ref, dest_ref, src_creds=src_creds, dest_creds=dest_creds)
        print(f"Verifying {dest_ref}")
        dest_image = dest_repo.get_image(tag)
        if dest_image["imageDigest"] != source_digest:
            print(
                f"WARNING: Digest mismatch for {tag}: \n"
                f"  Registry: {dest_image['imageDigest']}\n"
                f"  Source:   {source_digest}",
            )

    if receipt_file:
        receipt_data = {
            "source": {
                "repository": source_repo.uri,
                "tag": source_tag,
                "digest": source_digest,
            },
            "destination": {
                "repository": dest_repo.uri,
                "tags": list(dest_tags),
            },
            "image": {
                "id": inspect_data.get("Digest", ""),
                "tags": inspect_data.get("RepoTags", []),
                "labels": inspect_data.get("Labels", {}),
            },
        }
        json.dump(receipt_data, receipt_file, ensure_ascii=False, indent=2, sort_keys=True)

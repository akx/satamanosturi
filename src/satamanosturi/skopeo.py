from __future__ import annotations

import dataclasses
import json
import subprocess


@dataclasses.dataclass(frozen=True)
class Platform:
    os: str
    arch: str = ""
    variant: str = ""

    @classmethod
    def parse(cls, value: str) -> Platform:
        parts = value.split("/")
        if len(parts) == 1:
            return cls(os=parts[0])
        return cls(os=parts[0], arch=parts[1], variant=parts[2] if len(parts) > 2 else "")

    def __str__(self) -> str:
        s = self.os
        if self.arch:
            s += f"/{self.arch}"
            if self.variant:
                s += f"/{self.variant}"
        return s


DEFAULT_PLATFORM = Platform(os="linux")


def skopeo_copy(
    source: str,
    dest: str,
    *,
    src_creds: tuple[str, str] | None = None,
    dest_creds: tuple[str, str] | None = None,
) -> None:
    cmd = ["skopeo", "copy", "--all"]
    if src_creds:
        cmd.extend(["--src-creds", f"{src_creds[0]}:{src_creds[1]}"])
    if dest_creds:
        cmd.extend(["--dest-creds", f"{dest_creds[0]}:{dest_creds[1]}"])
    cmd.extend([source, dest])
    print(f"Running: skopeo copy {source} -> {dest}")
    subprocess.run(cmd, check=True)


def skopeo_inspect(
    image: str,
    *,
    creds: tuple[str, str] | None = None,
    raw: bool = False,
    platform: Platform = DEFAULT_PLATFORM,
) -> dict:
    cmd = ["skopeo", "inspect"]
    if raw:
        cmd.append("--raw")
    cmd.extend(["--override-os", platform.os])
    if platform.arch:
        cmd.extend(["--override-arch", platform.arch])
    if platform.variant:
        cmd.extend(["--override-variant", platform.variant])
    if creds:
        cmd.extend(["--creds", f"{creds[0]}:{creds[1]}"])
    cmd.append(image)
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    return json.loads(result.stdout)

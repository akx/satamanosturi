from __future__ import annotations

from satamanosturi.skopeo import Platform


def test_parse_os_arch():
    p = Platform.parse("linux/amd64")
    assert p.os == "linux"
    assert p.arch == "amd64"
    assert p.variant == ""


def test_parse_os_arch_variant():
    p = Platform.parse("linux/arm64/v8")
    assert p.os == "linux"
    assert p.arch == "arm64"
    assert p.variant == "v8"


def test_parse_arm_v7():
    p = Platform.parse("linux/arm/v7")
    assert p.os == "linux"
    assert p.arch == "arm"
    assert p.variant == "v7"


def test_parse_os_only():
    p = Platform.parse("linux")
    assert p.os == "linux"
    assert p.arch == ""
    assert p.variant == ""


def test_str_os_only():
    assert str(Platform(os="linux")) == "linux"


def test_str_without_variant():
    assert str(Platform(os="linux", arch="amd64")) == "linux/amd64"


def test_str_with_variant():
    assert str(Platform(os="linux", arch="arm64", variant="v8")) == "linux/arm64/v8"

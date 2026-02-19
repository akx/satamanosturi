from click.testing import CliRunner

from satamanosturi.__main__ import main


def test_smoke():
    CliRunner().invoke(main, ["--help"])

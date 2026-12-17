"""Validate the guide's shell examples without dispatching any CLI commands."""

import re
import shlex
from pathlib import Path

import pytest

from cbrain_cli.main import build_parser

GUIDE = Path(__file__).resolve().parents[1] / "docs" / "usage.md"


def test_usage_examples_parse():
    parser, _ = build_parser()
    examples = re.findall(r"^cbrain (.+)$", GUIDE.read_text(encoding="utf-8"), re.MULTILINE)
    assert examples
    for example in examples:
        argv = shlex.split(example)
        if "--help" in argv:
            with pytest.raises(SystemExit) as exit_info:
                parser.parse_args(argv)
            assert exit_info.value.code == 0
        else:
            args = parser.parse_args(argv)
            assert callable(args.func), example

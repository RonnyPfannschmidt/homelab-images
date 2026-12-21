"""The engine arguments `basaltqwen38abl`'s launcher hands to `basalt serve`.

Model Console keeps the ENGINE_ARGS of the first install, so an upgraded app
starts a new engine on old arguments. The launcher has to make those work, and
has to keep the refusal projection off for clients that never heard of it: the
engine's own default applies a loaded vector to every request.
"""

from __future__ import annotations

import runpy
import shlex
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml
from conftest import REPO_ROOT, render

CHART = REPO_ROOT / "olares-apps" / "basaltqwen38abl"

ServerArgs = Callable[[str], list[str]]


@pytest.fixture
def server_args(tmp_path: Path) -> ServerArgs:
    chart_values = yaml.safe_load((CHART / "values.yaml").read_text())
    values = tmp_path / "ci-values.yaml"
    values.write_text(
        yaml.safe_dump(
            {
                "workloads": {name: {"replicaCount": 0} for name in chart_values["workloads"]},
                "userspace": {"appData": "/tmp/appdata"},
            }
        )
    )
    [script] = [
        obj["data"]["launch-basalt.py"]
        for obj in render(CHART, values)
        if obj.get("kind") == "ConfigMap" and "launch-basalt.py" in obj["data"]
    ]
    launcher = tmp_path / "launch-basalt.py"
    launcher.write_text(script)
    result: ServerArgs = runpy.run_path(str(launcher))["server_args"]
    assert callable(result)
    return result


def option(args: list[str], name: str) -> str:
    assert args.count(name) == 1, args
    return args[args.index(name) + 1]


def test_default_arguments_start_two_slots_with_the_projection_off(server_args: ServerArgs) -> None:
    default = yaml.safe_load((CHART / "values.yaml").read_text())["olaresEnv"]["ENGINE_ARGS"]

    args = server_args(default)

    assert option(args, "--max-context") == "262144"
    assert option(args, "--max-running") == "2"
    assert option(args, "--cvec-default") == "off"
    assert option(args, "--crash-resume") == "2"
    assert not {"--context", "--parallel", "--slot-full-context"} & set(args)


def test_a_removed_flag_in_kept_arguments_is_dropped(server_args: ServerArgs) -> None:
    assert "--slot-full-context" not in server_args("--parallel 2 --slot-full-context")


@pytest.mark.parametrize("given", ["--cvec-default on", "--cvec-default=on"])
def test_an_explicit_projection_default_is_kept(server_args: ServerArgs, given: str) -> None:
    args = server_args(f"--control-vector-scaled v.gguf:1.0 {given}")

    assert "--cvec-default off" not in shlex.join(args)
    assert given in shlex.join(args)


def test_no_projection_default_without_a_vector(server_args: ServerArgs) -> None:
    assert "--cvec-default" not in server_args("--context 262144")

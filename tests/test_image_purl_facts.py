# SPDX-License-Identifier: MIT

"""Image PURL facts: the repository_url qualifier and its override."""

import sys
import types
from pathlib import Path
from unittest.mock import Mock

import pytest


def class_function(name, namespace):
    """Execute the production BitBake adapter without requiring BitBake."""
    path = Path(__file__).resolve().parents[1] / "classes/cyclonedx-export.bbclass"
    lines = path.read_text().splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines) if line.startswith(f"def {name}("))
    end = start + 1
    while end < len(lines) and (not lines[end].strip() or lines[end][0].isspace()):
        end += 1
    exec(compile("".join(lines[start:end]), str(path), "exec"), namespace)
    return namespace[name]


@pytest.fixture
def facts(monkeypatch):
    oe = types.ModuleType("oe")
    oe.purl = types.SimpleNamespace(get_base_purl=lambda d: "pkg:yocto/meta-image/core-image@1.0")
    oe.buildcfg = types.SimpleNamespace(get_metadata_git_revision=lambda path: "abc123")
    monkeypatch.setitem(sys.modules, "oe", oe)
    monkeypatch.setitem(sys.modules, "oe.purl", oe.purl)
    monkeypatch.setitem(sys.modules, "oe.buildcfg", oe.buildcfg)
    namespace = {
        "bb": Mock(),
        "find_local_source_layer": lambda d, f: {"root": "/layers/meta-image", "name": "meta-image"},
        "get_layer_public_remote_url": lambda d, path, name: "ssh://git@internal.example/meta-image.git",
    }
    function = class_function("image_purl_facts", namespace)
    return lambda values: function(Mock(getVar=values.get))


def test_unset_override_uses_the_layer_remote(facts):
    assert facts({"FILE": "x.bb"}) == (
        "pkg:yocto/meta-image/core-image@1.0", "abc123", "ssh://git@internal.example/meta-image.git")


def test_empty_override_omits_the_repository_url(facts):
    assert facts({"FILE": "x.bb", "CYCLONEDX_IMAGE_PURL_REPOSITORY_URL": ""}) == (
        "pkg:yocto/meta-image/core-image@1.0", "abc123", None)


def test_override_replaces_the_layer_remote(facts):
    url = "https://github.com/example/meta-image.git"
    assert facts({"FILE": "x.bb", "CYCLONEDX_IMAGE_PURL_REPOSITORY_URL": url}) == (
        "pkg:yocto/meta-image/core-image@1.0", "abc123", url)

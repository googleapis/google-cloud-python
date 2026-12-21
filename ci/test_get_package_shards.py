# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Unit tests for ci/get_package_shards.py."""

from __future__ import annotations

import json
from unittest import mock

import get_package_shards as gps
import pytest


def _create_repo_layout(tmp_path):
    """Create a minimal monorepo layout with mixed package types."""
    # Handwritten package with tests/system
    (tmp_path / "packages" / "google-cloud-bigtable" / "tests" / "system").mkdir(
        parents=True
    )
    (
        tmp_path / "packages" / "google-cloud-bigtable" / ".repo-metadata.json"
    ).write_text(json.dumps({"library_type": "GAPIC_COMBO"}))

    # GAPIC_AUTO package that also has system tests (like google-cloud-compute)
    (tmp_path / "packages" / "google-cloud-compute" / "tests" / "system").mkdir(
        parents=True
    )
    (tmp_path / "packages" / "google-cloud-compute" / ".repo-metadata.json").write_text(
        json.dumps({"library_type": "GAPIC_AUTO"})
    )

    # GAPIC_AUTO package without system tests
    (tmp_path / "packages" / "google-cloud-asset").mkdir(parents=True)
    (tmp_path / "packages" / "google-cloud-asset" / ".repo-metadata.json").write_text(
        json.dumps({"library_type": "GAPIC_AUTO"})
    )

    # Package with system_tests/ directory (like google-auth)
    (tmp_path / "packages" / "google-auth" / "system_tests").mkdir(parents=True)

    # Package with tests/system_live/ directory (like gapic-generator)
    (tmp_path / "packages" / "gapic-generator" / "tests" / "system_live").mkdir(
        parents=True
    )

    # Package with tests/system.py file
    (tmp_path / "packages" / "sqlalchemy-bigquery" / "tests").mkdir(parents=True)
    (tmp_path / "packages" / "sqlalchemy-bigquery" / "tests" / "system.py").write_text(
        ""
    )

    # Preview package with system tests
    (
        tmp_path / "preview-packages" / "google-cloud-bigtable" / "tests" / "system"
    ).mkdir(parents=True)


class TestGetDisabledPackages:
    def test_parses_commas_whitespace_and_trailing_slashes(self, monkeypatch):
        monkeypatch.setenv(
            "DISABLED_PACKAGES",
            "packages/foo/, packages/bar \n baz/ ,",
        )
        assert gps.get_disabled_packages() == {"packages/foo", "packages/bar", "baz"}

    def test_empty_env(self, monkeypatch):
        monkeypatch.delenv("DISABLED_PACKAGES", raising=False)
        assert gps.get_disabled_packages() == set()


class TestGetPackagesFiltering:
    def test_system_tests_only_and_package_dirs(self, tmp_path, monkeypatch):
        _create_repo_layout(tmp_path)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("PACKAGE_DIRS", "packages")
        monkeypatch.setenv("SYSTEM_TESTS_ONLY", "true")
        monkeypatch.delenv("DISABLED_PACKAGES", raising=False)
        monkeypatch.delenv("PACKAGE_PREFIX", raising=False)

        pkgs = gps.get_packages()
        assert sorted(pkgs.keys()) == [
            "gapic-generator",
            "google-auth",
            "google-cloud-bigtable",
            "google-cloud-compute",
            "sqlalchemy-bigquery",
        ]
        assert pkgs["google-cloud-bigtable"] == ["packages/google-cloud-bigtable/"]

    def test_disabled_packages_supports_path_and_name(self, tmp_path, monkeypatch):
        _create_repo_layout(tmp_path)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("PACKAGE_DIRS", "packages")
        monkeypatch.setenv("SYSTEM_TESTS_ONLY", "true")
        monkeypatch.setenv(
            "DISABLED_PACKAGES",
            "packages/google-cloud-compute/, gapic-generator",
        )
        monkeypatch.delenv("PACKAGE_PREFIX", raising=False)

        pkgs = gps.get_packages()
        assert "google-cloud-compute" not in pkgs
        assert "gapic-generator" not in pkgs
        assert "google-cloud-bigtable" in pkgs

    def test_package_prefix_filters_sqlalchemy(self, tmp_path, monkeypatch):
        _create_repo_layout(tmp_path)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("PACKAGE_DIRS", "packages")
        monkeypatch.setenv("SYSTEM_TESTS_ONLY", "true")
        monkeypatch.setenv("PACKAGE_PREFIX", "sqlalchemy-")
        monkeypatch.delenv("DISABLED_PACKAGES", raising=False)

        pkgs = gps.get_packages()
        assert pkgs == {"sqlalchemy-bigquery": ["packages/sqlalchemy-bigquery/"]}

    def test_ci_change_with_system_tests_only_includes_gapic_auto_system_tests(
        self, tmp_path, monkeypatch
    ):
        _create_repo_layout(tmp_path)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("PACKAGE_DIRS", "packages")
        monkeypatch.setenv("SYSTEM_TESTS_ONLY", "true")
        monkeypatch.setenv("BUILD_TYPE", "presubmit")
        monkeypatch.setenv("TEST_ALL_PACKAGES", "false")
        monkeypatch.delenv("DISABLED_PACKAGES", raising=False)
        monkeypatch.delenv("PACKAGE_PREFIX", raising=False)

        with mock.patch.object(
            gps.subprocess,
            "check_output",
            return_value=b"ci/cloudbuild/system-test.yaml\n",
        ):
            pkgs = gps.get_packages_to_test()

        assert "google-cloud-compute" in pkgs
        assert "google-cloud-asset" not in pkgs


class TestMainShardIndex:
    def test_prints_requested_shard_or_empty(self, tmp_path, monkeypatch, capsys):
        _create_repo_layout(tmp_path)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("PACKAGE_DIRS", "packages")
        monkeypatch.setenv("SYSTEM_TESTS_ONLY", "true")
        monkeypatch.setenv("TEST_ALL_PACKAGES", "true")
        monkeypatch.setenv("MAX_SHARDS", "2")
        monkeypatch.setenv("MIN_SHARD_WEIGHT", "1")
        monkeypatch.delenv("DISABLED_PACKAGES", raising=False)
        monkeypatch.delenv("PACKAGE_PREFIX", raising=False)

        gps.main(["--shard-index", "0"])
        shard0 = capsys.readouterr().out.strip()
        assert shard0 != ""

        gps.main(["--shard-index", "99"])
        shard99 = capsys.readouterr().out.strip()
        assert shard99 == ""

    def test_rejects_negative_shard_index(self):
        with pytest.raises(SystemExit) as exc_info:
            gps.main(["--shard-index", "-1"])
        assert exc_info.value.code == 2

    def test_default_cli_preserves_json_and_github_output(
        self, tmp_path, monkeypatch, capsys
    ):
        _create_repo_layout(tmp_path)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("TEST_ALL_PACKAGES", "true")
        monkeypatch.setenv("MAX_SHARDS", "2")
        monkeypatch.setenv("MIN_SHARD_WEIGHT", "1")
        for var in (
            "PACKAGE_DIRS",
            "SYSTEM_TESTS_ONLY",
            "DISABLED_PACKAGES",
            "PACKAGE_PREFIX",
            "HANDWRITTEN_ONLY",
        ):
            monkeypatch.delenv(var, raising=False)
        gh_out = tmp_path / "github_output.txt"
        monkeypatch.setenv("GITHUB_OUTPUT", str(gh_out))

        gps.main([])
        stdout = capsys.readouterr().out.strip()
        shards = json.loads(stdout)
        assert len(shards) >= 1
        out_text = gh_out.read_text()
        assert f"matrix={stdout}\n" in out_text
        assert "packages=" in out_text
        assert "packages/google-cloud-asset/" in out_text
        assert "preview-packages/google-cloud-bigtable/" in out_text


class TestGroupPackagesBalancing:
    def test_minimizes_max_shard_weight_without_tail_overflow(self, monkeypatch):
        weights = {
            "bigquery-magics": 2,
            "django-google-spanner": 1,
            "gapic-generator": 1,
            "google-auth": 10,
            "google-cloud-bigquery": 13,
            "google-cloud-bigquery-storage": 9,
            "google-cloud-bigtable": 11,
            "google-cloud-compute": 8,
            "google-cloud-datastore": 8,
            "google-cloud-dns": 1,
            "google-cloud-error-reporting": 1,
            "google-cloud-firestore": 3,
            "google-cloud-logging": 10,
            "google-cloud-ndb": 12,
            "google-cloud-pubsub": 15,
            "google-cloud-spanner": 17,
            "google-cloud-spanner-dbapi-driver": 1,
            "google-cloud-storage": 11,
            "google-cloud-testutils": 1,
            "google-resumable-media": 1,
            "pandas-gbq": 12,
            "sqlalchemy-bigquery": 12,
            "sqlalchemy-spanner": 4,
        }
        packages_map = {name: [f"packages/{name}/"] for name in weights}
        monkeypatch.setenv("MAX_SHARDS", "5")
        monkeypatch.setenv("MIN_SHARD_WEIGHT", "10")
        monkeypatch.setenv(
            "PACKAGE_WEIGHTS",
            "\n".join(f"{name}: {w}" for name, w in weights.items()),
        )

        shards = gps.group_packages(packages_map)
        assert len(shards) == 5

        shard_weights = []
        flattened_names = []
        for shard in shards:
            names = [
                p.rstrip("/").split("/", 1)[1] for p in shard["packages"].split()
            ]
            flattened_names.extend(names)
            shard_weights.append(sum(weights[n] for n in names))

        # Preserves strict alphabetical contiguous grouping.
        assert flattened_names == sorted(weights.keys())
        # Optimal contiguous max weight is 37 (vs. 59 under greedy average cutoff).
        assert max(shard_weights) == 37
        assert shard_weights == [36, 32, 37, 31, 28]

    def test_respects_min_shard_weight_for_small_prs(self, monkeypatch):
        packages_map = {
            "pkg-a": ["packages/pkg-a/"],
            "pkg-b": ["packages/pkg-b/"],
            "pkg-c": ["packages/pkg-c/"],
        }
        monkeypatch.setenv("MAX_SHARDS", "5")
        monkeypatch.setenv("MIN_SHARD_WEIGHT", "10")
        monkeypatch.setenv("PACKAGE_WEIGHTS", "pkg-a: 2\npkg-b: 3\npkg-c: 4\n")

        shards = gps.group_packages(packages_map)
        assert len(shards) == 1
        assert shards[0]["is_sharded"] is False
        assert shards[0]["packages"] == "packages/pkg-a/ packages/pkg-b/ packages/pkg-c/"

    def test_single_shard_when_max_shards_is_one(self, monkeypatch):
        packages_map = {
            "pkg-a": ["packages/pkg-a/"],
            "pkg-b": ["packages/pkg-b/"],
        }
        monkeypatch.setenv("MAX_SHARDS", "1")
        monkeypatch.setenv("MIN_SHARD_WEIGHT", "1")
        monkeypatch.setenv("PACKAGE_WEIGHTS", "pkg-a: 15\npkg-b: 15\n")

        shards = gps.group_packages(packages_map)
        assert len(shards) == 1
        assert shards[0]["is_sharded"] is False
        assert shards[0]["packages"] == "packages/pkg-a/ packages/pkg-b/"

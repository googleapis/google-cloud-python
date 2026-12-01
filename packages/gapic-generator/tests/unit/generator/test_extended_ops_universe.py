# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Generator-level exhaustive tests for Extended Operations universe helpers."""

import ast
import copy
import dataclasses
import os
from collections.abc import Mapping
from typing import Any, Optional, Union

import pytest
from google.api_core import client_options as client_options_lib

from gapic.generator import generator
from gapic.schema import metadata
from gapic.utils import Options

DEFAULT_UNIVERSE = "googleapis.com"
CUSTOM_UNIVERSE = "apis-tpclp.goog"
CHILD_UNIVERSE = "child.goog"
PARENT_ENDPOINT = "custom.endpoint:443"
CHILD_ENDPOINT = "child.endpoint:443"
API_KEY = "secret"
CREDENTIALS_FILE = "creds.json"
QUOTA_PROJECT_ID = "qp-1"


@dataclasses.dataclass
class _MinimalNaming:
    module_namespace: tuple[str, ...] = ("google", "cloud")
    versioned_module_name: str = "compute_v1"
    warehouse_package_name: str = "google-cloud-compute"


@dataclasses.dataclass
class _MinimalService:
    any_extended_operations_methods: bool
    name: str = "Instances"
    host: str = "compute.googleapis.com"
    oauth_scopes: tuple[str, ...] = ("https://www.googleapis.com/auth/compute",)
    methods: dict[str, Any] = dataclasses.field(default_factory=dict)
    has_lro: bool = False
    has_resumable_upload_methods: bool = False
    meta: metadata.Metadata = dataclasses.field(default_factory=metadata.Metadata)


@dataclasses.dataclass
class _MinimalApi:
    services: dict[str, Any]
    naming: _MinimalNaming = dataclasses.field(default_factory=_MinimalNaming)
    has_location_mixin: bool = False
    has_operations_mixin: bool = False
    has_iam_mixin: bool = False
    all_method_settings: dict[str, Any] = dataclasses.field(default_factory=dict)
    mixin_api_methods: dict[str, Any] = dataclasses.field(default_factory=dict)
    subpackages: dict[str, Any] = dataclasses.field(default_factory=dict)

    def get_extended_operations_services(self, service: Any) -> list[Any]:
        return []


def _render_base_transport(*, any_extended_operations_methods: bool) -> str:
    opts = Options.build("transport=grpc+rest")
    gen = generator.Generator(opts)
    service = _MinimalService(
        any_extended_operations_methods=any_extended_operations_methods
    )
    api = _MinimalApi(services={"Instances": service})
    template = gen._env.get_template(
        "%namespace/%name_%version/%sub/services/%service/transports/base.py.j2"
    )
    return template.render(api=api, service=service, opts=opts)


@pytest.fixture(scope="module")
def inherit_universe_helper():
    """Extract and load _inherit_universe_in_client_options from rendered template."""
    rendered = _render_base_transport(any_extended_operations_methods=True)
    tree = ast.parse(rendered)
    func_node = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "_inherit_universe_in_client_options"
    )
    module = ast.Module(body=[func_node], type_ignores=[])
    namespace: dict[str, Any] = {
        "Any": Any,
        "Mapping": Mapping,
        "Optional": Optional,
        "Union": Union,
        "_DEFAULT_UNIVERSE": DEFAULT_UNIVERSE,
        "client_options_lib": client_options_lib,
        "copy": copy,
        "os": os,
    }
    exec(compile(module, "<transports/base.py.j2>", "exec"), namespace)
    return namespace["_inherit_universe_in_client_options"]


@pytest.fixture(autouse=True)
def _clean_universe_env(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", raising=False)


def test_non_extended_ops_service_emits_no_extended_ops_helpers():
    rendered = _render_base_transport(any_extended_operations_methods=False)

    assert "_inherit_universe_in_client_options" not in rendered
    assert "_extended_operations_client_options" not in rendered
    assert "_configure_extended_operations_client_options" not in rendered


@pytest.mark.parametrize(
    (
        "parent_universe",
        "options_input",
        "parent_api_endpoint",
        "clear_credentials",
        "expected",
    ),
    [
        pytest.param(
            DEFAULT_UNIVERSE,
            None,
            PARENT_ENDPOINT,
            False,
            {"api_endpoint": PARENT_ENDPOINT},
            id="none_gdu_with_parent_endpoint_only",
        ),
        pytest.param(
            CUSTOM_UNIVERSE,
            None,
            "",
            False,
            {"universe_domain": CUSTOM_UNIVERSE},
            id="none_custom_universe_with_empty_parent_endpoint",
        ),
        pytest.param(
            CUSTOM_UNIVERSE,
            None,
            PARENT_ENDPOINT,
            False,
            {
                "universe_domain": CUSTOM_UNIVERSE,
                "api_endpoint": PARENT_ENDPOINT,
            },
            id="none_inherits_universe_and_endpoint",
        ),
        pytest.param(
            DEFAULT_UNIVERSE,
            {},
            None,
            False,
            {},
            id="empty_mapping_gdu_leaves_universe_unset",
        ),
        pytest.param(
            CUSTOM_UNIVERSE,
            {"quota_project_id": QUOTA_PROJECT_ID, "api_key": API_KEY},
            PARENT_ENDPOINT,
            True,
            {
                "universe_domain": CUSTOM_UNIVERSE,
                "api_endpoint": PARENT_ENDPOINT,
                "quota_project_id": QUOTA_PROJECT_ID,
            },
            id="mapping_inherits_and_clears_api_key",
        ),
        pytest.param(
            CUSTOM_UNIVERSE,
            {
                "quota_project_id": QUOTA_PROJECT_ID,
                "credentials_file": CREDENTIALS_FILE,
            },
            PARENT_ENDPOINT,
            True,
            {
                "universe_domain": CUSTOM_UNIVERSE,
                "api_endpoint": PARENT_ENDPOINT,
                "quota_project_id": QUOTA_PROJECT_ID,
            },
            id="mapping_inherits_and_clears_credentials_file",
        ),
        pytest.param(
            CUSTOM_UNIVERSE,
            {"api_endpoint": CHILD_ENDPOINT, "api_key": API_KEY},
            PARENT_ENDPOINT,
            False,
            {
                "universe_domain": CUSTOM_UNIVERSE,
                "api_endpoint": CHILD_ENDPOINT,
                "api_key": API_KEY,
            },
            id="mapping_child_endpoint_preserved_without_cred_clear",
        ),
        pytest.param(
            DEFAULT_UNIVERSE,
            {"universe_domain": CHILD_UNIVERSE, "api_key": API_KEY},
            PARENT_ENDPOINT,
            False,
            {"universe_domain": CHILD_UNIVERSE, "api_key": API_KEY},
            id="mapping_child_universe_blocks_parent_endpoint",
        ),
        pytest.param(
            DEFAULT_UNIVERSE,
            client_options_lib.ClientOptions(quota_project_id=QUOTA_PROJECT_ID),
            PARENT_ENDPOINT,
            False,
            {
                "api_endpoint": PARENT_ENDPOINT,
                "quota_project_id": QUOTA_PROJECT_ID,
            },
            id="client_options_gdu_inherits_endpoint_only",
        ),
        pytest.param(
            CUSTOM_UNIVERSE,
            client_options_lib.ClientOptions(
                api_endpoint=CHILD_ENDPOINT,
                api_key=API_KEY,
            ),
            PARENT_ENDPOINT,
            False,
            {
                "universe_domain": CUSTOM_UNIVERSE,
                "api_endpoint": CHILD_ENDPOINT,
                "api_key": API_KEY,
            },
            id="client_options_preserves_child_endpoint_and_credentials",
        ),
        pytest.param(
            CUSTOM_UNIVERSE,
            client_options_lib.ClientOptions(api_key=API_KEY),
            PARENT_ENDPOINT,
            True,
            {
                "universe_domain": CUSTOM_UNIVERSE,
                "api_endpoint": PARENT_ENDPOINT,
            },
            id="client_options_inherits_and_clears_api_key",
        ),
        pytest.param(
            CUSTOM_UNIVERSE,
            client_options_lib.ClientOptions(credentials_file=CREDENTIALS_FILE),
            PARENT_ENDPOINT,
            True,
            {
                "universe_domain": CUSTOM_UNIVERSE,
                "api_endpoint": PARENT_ENDPOINT,
            },
            id="client_options_inherits_and_clears_credentials_file",
        ),
        pytest.param(
            CUSTOM_UNIVERSE,
            client_options_lib.ClientOptions(
                universe_domain=CHILD_UNIVERSE,
                api_key=API_KEY,
            ),
            PARENT_ENDPOINT,
            True,
            {"universe_domain": CHILD_UNIVERSE},
            id="client_options_child_universe_blocks_parent_endpoint",
        ),
    ],
)
def test_inherit_universe_propagates_options(
    inherit_universe_helper,
    parent_universe,
    options_input,
    parent_api_endpoint,
    clear_credentials,
    expected,
):
    options = copy.deepcopy(options_input)

    inherited = inherit_universe_helper(
        parent_universe,
        options,
        parent_api_endpoint=parent_api_endpoint,
        clear_credentials=clear_credentials,
    )

    assert inherited is not None
    assert inherited.universe_domain == expected.get("universe_domain")
    assert inherited.api_endpoint == expected.get("api_endpoint")
    assert inherited.api_key == expected.get("api_key")
    assert inherited.credentials_file == expected.get("credentials_file")
    assert inherited.quota_project_id == expected.get("quota_project_id")


@pytest.mark.parametrize(
    "parent_endpoint",
    [
        pytest.param(None, id="none_parent_endpoint"),
        pytest.param("", id="empty_parent_endpoint"),
    ],
)
def test_inherit_universe_gdu_none_returns_none(
    inherit_universe_helper, parent_endpoint
):
    assert (
        inherit_universe_helper(
            DEFAULT_UNIVERSE, None, parent_api_endpoint=parent_endpoint
        )
        is None
    )


@pytest.mark.parametrize(
    "clear_credentials",
    [
        pytest.param(False, id="keep_credentials"),
        pytest.param(True, id="clear_credentials_noop"),
    ],
)
def test_inherit_universe_unchanged_returns_same_instance(
    inherit_universe_helper, clear_credentials
):
    unchanged_opts = client_options_lib.ClientOptions(quota_project_id=QUOTA_PROJECT_ID)

    inherited = inherit_universe_helper(
        DEFAULT_UNIVERSE,
        unchanged_opts,
        clear_credentials=clear_credentials,
    )

    assert inherited is unchanged_opts


def test_inherit_universe_preserves_caller_inputs(inherit_universe_helper):
    raw_dict = {"quota_project_id": QUOTA_PROJECT_ID, "api_key": API_KEY}
    parent_opts = client_options_lib.ClientOptions(credentials_file=CREDENTIALS_FILE)

    inherited_from_dict = inherit_universe_helper(
        CUSTOM_UNIVERSE, raw_dict, clear_credentials=True
    )
    inherited_from_opts = inherit_universe_helper(
        CUSTOM_UNIVERSE, parent_opts, clear_credentials=True
    )

    assert raw_dict == {"quota_project_id": QUOTA_PROJECT_ID, "api_key": API_KEY}
    assert inherited_from_dict.api_key is None
    assert inherited_from_opts is not parent_opts
    assert parent_opts.credentials_file == CREDENTIALS_FILE
    assert inherited_from_opts.credentials_file is None


@pytest.mark.parametrize(
    "env_value,expected_universe",
    [
        pytest.param("  googleapis.com  ", None, id="whitespace_padded_gdu"),
        pytest.param(
            CUSTOM_UNIVERSE, DEFAULT_UNIVERSE, id="tpc_env_requires_explicit_gdu"
        ),
        pytest.param("", DEFAULT_UNIVERSE, id="empty_env_requires_explicit_gdu"),
        pytest.param(
            "   ", DEFAULT_UNIVERSE, id="whitespace_env_requires_explicit_gdu"
        ),
    ],
)
def test_inherit_universe_env_override_and_whitespace(
    inherit_universe_helper, monkeypatch, env_value, expected_universe
):
    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", env_value)

    inherited = inherit_universe_helper(DEFAULT_UNIVERSE, None)

    if expected_universe is None:
        assert inherited is None
    else:
        assert inherited is not None
        assert inherited.universe_domain == expected_universe
        assert inherited.api_endpoint is None


def test_inherit_universe_invalid_type_raises(inherit_universe_helper):
    with pytest.raises(
        TypeError,
        match=r"ClientOptions instance, Mapping, or None; got str",
    ):
        inherit_universe_helper(DEFAULT_UNIVERSE, "invalid")

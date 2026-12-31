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

"""Tests for deduplicated sync/async transport wrapping and message prep."""

import importlib
import json
import sys
from pathlib import Path
from unittest import mock

import pytest
import yaml
from gapic.generator import generator
from gapic.schema import api as api_schema
from gapic.utils import Options
from google.api import annotations_pb2, client_pb2, http_pb2
from google.auth import credentials as ga_credentials
from google.protobuf import descriptor_pb2


def _build_api_schema(
    tmp_path: Path,
    *,
    rest_async_io_enabled: bool,
    include_resumable: bool = False,
):
    file_pb = descriptor_pb2.FileDescriptorProto(
        name="widget.proto",
        package="example.widget.v1",
        syntax="proto3",
        options=descriptor_pb2.FileOptions(
            java_package="com.example.widget.v1",
        ),
        message_type=[
            descriptor_pb2.DescriptorProto(name="EchoRequest"),
            descriptor_pb2.DescriptorProto(name="EchoResponse"),
        ],
        service=[
            descriptor_pb2.ServiceDescriptorProto(
                name="WidgetService",
                method=[
                    descriptor_pb2.MethodDescriptorProto(
                        name="Echo",
                        input_type=".example.widget.v1.EchoRequest",
                        output_type=".example.widget.v1.EchoResponse",
                    ),
                ],
            ),
        ],
    )
    echo_pb = file_pb.service[0].method[0]
    echo_pb.options.Extensions[annotations_pb2.http].CopyFrom(
        http_pb2.HttpRule(post="/v1/echo", body="*")
    )
    file_pb.service[0].options.Extensions[client_pb2.default_host] = "widget.example.com"
    file_pb.service[0].options.Extensions[client_pb2.oauth_scopes] = (
        "https://www.googleapis.com/auth/cloud-platform"
    )

    if include_resumable:
        upload_pb = descriptor_pb2.MethodDescriptorProto(
            name="UploadMedia",
            input_type=".example.widget.v1.EchoRequest",
            output_type=".example.widget.v1.EchoResponse",
        )
        upload_pb.options.Extensions[annotations_pb2.http].CopyFrom(
            http_pb2.HttpRule(post="/upload/v1/widgets", body="*")
        )
        file_pb.service[0].method.append(upload_pb)

    retry_config = {
        "methodConfig": [
            {
                "name": [{"service": "example.widget.v1.WidgetService", "method": "Echo"}],
                "timeout": "10s",
                "retryPolicy": {
                    "initialBackoff": "0.1s",
                    "maxBackoff": "5s",
                    "backoffMultiplier": 1.3,
                    "retryableStatusCodes": ["UNAVAILABLE"],
                },
            }
        ]
    }
    service_yaml = {
        "publishing": {
            "library_settings": [
                {
                    "version": "example.widget.v1",
                    "python_settings": {
                        "experimental_features": {
                            "rest_async_io_enabled": rest_async_io_enabled,
                        }
                    },
                }
            ]
        }
    }
    retry_file = tmp_path / "retry.json"
    retry_file.write_text(json.dumps(retry_config), encoding="utf-8")
    yaml_file = tmp_path / "service.yaml"
    yaml_file.write_text(yaml.safe_dump(service_yaml), encoding="utf-8")

    opts = Options.build(
        f"transport=grpc+rest,service-yaml={yaml_file},retry-config={retry_file}"
    )
    schema = api_schema.API.build([file_pb], opts=opts)
    return schema, opts


def _render_transport_templates(
    tmp_path: Path,
    *,
    rest_async_io_enabled: bool,
    include_resumable: bool = False,
) -> dict[str, str]:
    schema, opts = _build_api_schema(
        tmp_path,
        rest_async_io_enabled=rest_async_io_enabled,
        include_resumable=include_resumable,
    )
    gen = generator.Generator(opts)
    service = schema.services["example.widget.v1.WidgetService"]
    prefix = "%namespace/%name_%version/%sub/services/%service/transports"
    names = ("base.py.j2", "grpc_asyncio.py.j2", "rest_base.py.j2", "rest_asyncio.py.j2")
    return {
        name: gen._env.get_template(f"{prefix}/{name}").render(
            api=schema, service=service, opts=opts
        )
        for name in names
    }


def _load_transport_modules(
    tmp_path: Path, rendered: dict[str, str], monkeypatch: pytest.MonkeyPatch
):
    pkg_root = tmp_path / "rendered_pkg"
    transports_dir = (
        pkg_root
        / "example"
        / "widget_v1"
        / "services"
        / "widget_service"
        / "transports"
    )
    types_dir = pkg_root / "example" / "widget_v1" / "types"
    transports_dir.mkdir(parents=True, exist_ok=True)
    types_dir.mkdir(parents=True, exist_ok=True)

    for pkg_dir in (
        pkg_root / "example",
        pkg_root / "example" / "widget_v1",
        pkg_root / "example" / "widget_v1" / "services",
        pkg_root / "example" / "widget_v1" / "services" / "widget_service",
        transports_dir,
        types_dir,
    ):
        (pkg_dir / "__init__.py").write_text("", encoding="utf-8")

    (pkg_root / "example" / "widget_v1" / "gapic_version.py").write_text(
        '__version__ = "0.0.1"\n', encoding="utf-8"
    )
    (pkg_root / "example" / "widget_v1" / "_compat.py").write_text(
        "ASYNC_WRAP_METHOD_SUPPORTS_KIND = True\n"
        "SUPPORTS_DEFAULT_HOST = True\n"
        "WRAP_METHOD_SUPPORTS_TRACING = True\n"
        "_observability = None\n"
        "def apply_async_channel_interceptors(ch, *args, **kwargs):\n"
        "    return ch\n"
        "def transcode_request(*args, **kwargs):\n"
        "    return {}\n"
        "def trace_http_request(*args, **kwargs):\n"
        "    return None\n",
        encoding="utf-8",
    )
    (types_dir / "widget.py").write_text(
        "class EchoRequest:\n"
        "    pass\n\n"
        "class EchoResponse:\n"
        "    pass\n",
        encoding="utf-8",
    )
    (transports_dir / "grpc.py").write_text(
        "from .base import DEFAULT_CLIENT_INFO\n\n"
        "class WidgetServiceGrpcTransport:\n"
        "    pass\n",
        encoding="utf-8",
    )
    for fname in ("base.py", "grpc_asyncio.py", "rest_base.py", "rest_asyncio.py"):
        (transports_dir / fname).write_text(rendered[f"{fname}.j2"], encoding="utf-8")

    for name in list(sys.modules):
        if name == "example" or name.startswith("example."):
            monkeypatch.delitem(sys.modules, name, raising=False)
    monkeypatch.syspath_prepend(str(pkg_root))
    importlib.invalidate_caches()

    prefix = "example.widget_v1.services.widget_service.transports"
    return (
        importlib.import_module(f"{prefix}.base"),
        importlib.import_module(f"{prefix}.grpc_asyncio"),
        importlib.import_module(f"{prefix}.rest_base"),
        importlib.import_module(f"{prefix}.rest_asyncio"),
    )


def test_shared_macros_removes_prep_wrapped_messages_async_method():
    macros_path = (
        Path(__file__).resolve().parents[3]
        / "gapic"
        / "templates"
        / "%namespace"
        / "%name_%version"
        / "%sub"
        / "services"
        / "%service"
        / "_shared_macros.j2"
    )
    content = macros_path.read_text(encoding="utf-8")
    assert "macro prep_wrapped_messages_async_method" not in content


def test_async_transports_inherit_prep_wrapped_messages(tmp_path: Path):
    rendered = _render_transport_templates(tmp_path, rest_async_io_enabled=True)
    base_src = rendered["base.py.j2"]
    grpc_async_src = rendered["grpc_asyncio.py.j2"]
    rest_async_src = rendered["rest_asyncio.py.j2"]

    assert "def _wrap_rpc(" in base_src
    assert "_is_async: bool = False" in base_src
    assert "_retry_type = retries.Retry" in base_src
    assert "def _prep_wrapped_messages(" in base_src

    assert "def _prep_wrapped_messages(" not in grpc_async_src
    assert "_is_async: bool = True" in grpc_async_src
    assert "_retry_type = retries.AsyncRetry" in grpc_async_src

    assert "def _prep_wrapped_messages(" not in rest_async_src
    assert "_is_async: bool = True" in rest_async_src
    assert "_retry_type = retries.AsyncRetry" in rest_async_src


def test_partial_rest_asyncio_uses_supported_method_names_without_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    rendered = _render_transport_templates(
        tmp_path,
        rest_async_io_enabled=False,
        include_resumable=True,
    )
    rest_async_src = rendered["rest_asyncio.py.j2"]
    assert "def _prep_wrapped_messages(" not in rest_async_src
    assert "_is_async: bool = True" in rest_async_src
    assert "_retry_type = retries.AsyncRetry" in rest_async_src

    base_mod, _, _, rest_async_mod = _load_transport_modules(
        tmp_path, rendered, monkeypatch
    )
    assert (
        rest_async_mod.AsyncWidgetServiceRestTransport._prep_wrapped_messages
        is base_mod.WidgetServiceTransport._prep_wrapped_messages
    )

    upload_stub = mock.MagicMock(name="upload_media_stub")

    class _PartialAsyncRestTransport(rest_async_mod.AsyncWidgetServiceRestTransport):
        def __init__(self):
            self._credentials = ga_credentials.AnonymousCredentials()
            self._host = "widget.example.com:443"
            self._client_options = None
            self._default_host = self._host
            self._wrapped_methods = {}

        @property
        def upload_media(self):
            return upload_stub

    transport = _PartialAsyncRestTransport()
    with mock.patch.object(
        base_mod.gapic_v1.method_async,
        "wrap_method",
        side_effect=lambda fn, **kw: ("async", fn, kw),
    ) as async_wrap:
        transport._prep_wrapped_messages(base_mod.DEFAULT_CLIENT_INFO)
        async_wrap.assert_called_once()
        assert upload_stub in transport._wrapped_methods
        assert len(transport._wrapped_methods) == 1


def test_runtime_sync_and_async_wrapping_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    rendered = _render_transport_templates(tmp_path, rest_async_io_enabled=True)
    base_mod, grpc_async_mod, _, _ = _load_transport_modules(
        tmp_path, rendered, monkeypatch
    )

    stub = mock.MagicMock(name="echo_stub")

    class _TestableSyncTransport(base_mod.WidgetServiceTransport):
        @property
        def echo(self):
            return stub

    base_transport = _TestableSyncTransport(
        credentials=ga_credentials.AnonymousCredentials()
    )
    assert getattr(base_transport, "_is_async", None) is False
    assert getattr(base_transport, "_retry_type", None) is base_mod.retries.Retry

    with mock.patch.object(
        base_mod.gapic_v1.method, "wrap_method", side_effect=lambda fn, **kw: ("sync", fn, kw)
    ) as sync_wrap, mock.patch.object(
        base_mod.gapic_v1.method_async, "wrap_method"
    ) as async_wrap:
        base_transport._prep_wrapped_messages(base_mod.DEFAULT_CLIENT_INFO)
        sync_wrap.assert_called_once()
        async_wrap.assert_not_called()
        assert isinstance(sync_wrap.call_args.kwargs["default_retry"], base_mod.retries.Retry)

    # Verify explicit _wrap_method / _wrap_async_method Era 1 & Era 2 fallbacks via _wrap_rpc.
    with mock.patch.object(base_mod, "_WRAP_METHOD_SUPPORTS_TRACING", False), mock.patch.object(
        base_mod, "_WRAP_METHOD_SUPPORTS_KIND", True
    ), mock.patch.object(
        base_mod, "_ASYNC_WRAP_METHOD_SUPPORTS_TRACING", False
    ), mock.patch.object(
        base_mod, "_ASYNC_WRAP_METHOD_SUPPORTS_KIND", False
    ), mock.patch.object(
        base_mod.gapic_v1.method, "wrap_method"
    ) as sync_wrap, mock.patch.object(
        base_mod.gapic_v1.method_async, "wrap_method"
    ) as async_wrap:
        base_transport._wrap_method(
            stub, client_options="co", method_name="m", is_streaming=False, kind="grpc"
        )
        assert "client_options" not in sync_wrap.call_args.kwargs
        assert "kind" not in sync_wrap.call_args.kwargs
        base_transport._wrap_async_method(
            stub, client_options="co", method_name="m", is_streaming=False, kind="grpc"
        )
        assert "client_options" not in async_wrap.call_args.kwargs
        assert "kind" not in async_wrap.call_args.kwargs

    assert (
        grpc_async_mod.WidgetServiceGrpcAsyncIOTransport._prep_wrapped_messages
        is base_mod.WidgetServiceTransport._prep_wrapped_messages
    )

    class _TestableAsyncTransport(grpc_async_mod.WidgetServiceGrpcAsyncIOTransport):
        def __init__(self):
            self._credentials = ga_credentials.AnonymousCredentials()
            self._host = "widget.example.com:443"
            self._client_options = None
            self._default_host = self._host
            self._wrapped_methods = {}

        @property
        def echo(self):
            return stub

    async_transport = _TestableAsyncTransport()
    with mock.patch.object(base_mod.gapic_v1.method, "wrap_method") as sync_wrap, mock.patch.object(
        base_mod.gapic_v1.method_async,
        "wrap_method",
        side_effect=lambda fn, **kw: ("async", fn, kw),
    ) as async_wrap:
        async_transport._prep_wrapped_messages(base_mod.DEFAULT_CLIENT_INFO)
        async_wrap.assert_called_once()
        sync_wrap.assert_not_called()
        assert isinstance(
            async_wrap.call_args.kwargs["default_retry"],
            grpc_async_mod.retries.AsyncRetry,
        )

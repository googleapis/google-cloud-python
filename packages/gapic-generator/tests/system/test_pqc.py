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

import json
import os
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import textwrap
import time
from pathlib import Path

import grpc
import pytest
from google import showcase
from packaging.version import Version

OPENSSL_MLKEM1024_CONF = textwrap.dedent(
    """\
    openssl_conf = openssl_init

    [openssl_init]
    ssl_conf = ssl_module

    [ssl_module]
    system_default = tls_system_default

    [tls_system_default]
    Groups = MLKEM1024
    """
)

_REST_MLKEM1024_PROBE_SCRIPT = textwrap.dedent(
    """\
    import json
    import os

    from google import showcase
    from google.auth import credentials as ga_credentials
    from google.showcase import EchoClient
    from google.showcase_v1beta1.services.echo.transports import EchoRestInterceptor


    class _MetadataInterceptor(EchoRestInterceptor):
        def __init__(self):
            self.response_metadata = []

        def post_echo_with_metadata(self, response, metadata):
            self.response_metadata = list(metadata)
            return response, metadata


    interceptor = _MetadataInterceptor()
    transport_cls = EchoClient.get_transport_class("rest")
    transport = transport_cls(
        credentials=ga_credentials.AnonymousCredentials(),
        host=os.environ["SHOWCASE_HOST"],
        url_scheme="https",
        interceptor=interceptor,
    )
    transport._session.verify = os.environ["SHOWCASE_CA_CERT"]

    client = EchoClient(transport=transport)
    response = client.echo(
        request=showcase.EchoRequest(content="Verify ML-KEM-1024 connection.")
    )
    headers = {k.lower(): v for k, v in interceptor.response_metadata}
    print(
        json.dumps(
            {
                "content": response.content,
                "x-showcase-tls-group": headers.get("x-showcase-tls-group"),
                "x-showcase-tls-client-supported-groups": headers.get(
                    "x-showcase-tls-client-supported-groups"
                ),
            }
        )
    )
    """
)


@pytest.fixture(autouse=True)
def require_tls(use_tls):
    if not use_tls:
        pytest.skip(
            "PQC integration test requires standard TLS (--tls flag) to be enabled."
        )


def _verify_pqc_metadata(interceptor, transport_name):
    """Extracts and verifies negotiated PQC group and supported groups from interceptor metadata."""
    response_metadata = getattr(interceptor, "response_metadata", []) or []
    headers = {key.lower(): value for key, value in response_metadata}
    negotiated_group = headers.get("x-showcase-tls-group")
    supported_groups = headers.get("x-showcase-tls-client-supported-groups")

    assert negotiated_group is not None, (
        "Failed: Showcase server did not return negotiated TLS group header."
    )
    assert supported_groups is not None, (
        "Failed: Showcase server did not return client advertised supported groups."
    )

    # Enforce PQC compliance by verifying a post-quantum MLKEM group was negotiated.
    # Substring check ("MLKEM" in ...) ensures compatibility across different transport and library group strings.
    assert "MLKEM" in negotiated_group, (
        f"Failed: {transport_name} Connection did not negotiate a post-quantum MLKEM group! Negotiated: {negotiated_group}"
    )


def _find_free_ports(count):
    """Finds `count` distinct available ephemeral localhost TCP ports."""
    sockets = []
    try:
        for _ in range(count):
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.bind(("127.0.0.1", 0))
            sockets.append(sock)
        return [sock.getsockname()[1] for sock in sockets]
    finally:
        for sock in sockets:
            sock.close()


def _ca_cert_ready(ca_cert_path):
    """Returns True once the Auto-TLS CA PEM file has been completely written."""
    try:
        return "END CERTIFICATE" in ca_cert_path.read_text(encoding="utf-8")
    except OSError:
        return False


def _resolve_showcase_binary():
    """Locates a gapic-showcase binary supporting --tls-groups (v0.45.0+)."""
    candidates = []
    path_bin = shutil.which("gapic-showcase")
    if path_bin:
        candidates.append(path_bin)

    ci_bin = Path("/usr/src/showcase/gapic-showcase")
    if ci_bin.is_file() and str(ci_bin) not in candidates:
        candidates.append(str(ci_bin))

    for candidate in candidates:
        try:
            result = subprocess.run(
                [candidate, "run", "--help"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if "--tls-groups" in result.stdout or "--tls-groups" in result.stderr:
                return candidate
        except (OSError, subprocess.SubprocessError):
            continue

    return None


@pytest.fixture(scope="module")
def mlkem1024_showcase_server():
    """Spawns an isolated gapic-showcase server pinned to ML-KEM-1024 (0x0202)."""
    showcase_bin = _resolve_showcase_binary()
    if not showcase_bin:
        pytest.skip(
            "ML-KEM-1024 test requires a gapic-showcase >= 0.45.0 binary on PATH "
            "or at /usr/src/showcase/gapic-showcase."
        )

    port, fallback_port = _find_free_ports(2)
    with tempfile.TemporaryDirectory(prefix="showcase_mlkem1024_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        ca_cert_path = tmp_path / "showcase-ca.pem"
        log_path = tmp_path / "showcase.log"
        cmd = [
            showcase_bin,
            "run",
            "--port",
            f":{port}",
            "--fallback-port",
            f":{fallback_port}",
            "--tls",
            "--tls-groups",
            "0x0202",
            "--ca-cert-output-file",
            str(ca_cert_path),
        ]
        with log_path.open("w+", encoding="utf-8") as log_file:
            proc = subprocess.Popen(
                cmd,
                stdout=log_file,
                stderr=subprocess.STDOUT,
            )
            try:
                deadline = time.monotonic() + 15.0
                ready = False
                while time.monotonic() < deadline:
                    if proc.poll() is not None:
                        log_file.flush()
                        logs = log_path.read_text(encoding="utf-8", errors="replace")
                        raise RuntimeError(
                            f"gapic-showcase exited early (rc={proc.returncode}): "
                            f"{logs}"
                        )
                    if _ca_cert_ready(ca_cert_path):
                        try:
                            with socket.create_connection(
                                ("127.0.0.1", port), timeout=0.2
                            ):
                                ready = True
                                break
                        except OSError:
                            pass
                    time.sleep(0.1)

                if not ready:
                    log_file.flush()
                    logs = log_path.read_text(encoding="utf-8", errors="replace")
                    raise TimeoutError(
                        f"Timed out waiting for gapic-showcase on localhost:{port}. "
                        f"Logs:\n{logs}"
                    )

                yield f"localhost:{port}", str(ca_cert_path)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)


def _run_rest_mlkem1024_probe(host, ca_cert_path, openssl_conf_path=None):
    """Executes the REST Echo probe in a clean subprocess so OpenSSL loads OPENSSL_CONF fresh."""
    env = os.environ.copy()
    env["SHOWCASE_HOST"] = host
    env["SHOWCASE_CA_CERT"] = ca_cert_path
    # requests prioritizes REQUESTS_CA_BUNDLE / CURL_CA_BUNDLE over session.verify,
    # and local proxies break direct TLS connections to localhost.
    for var in (
        "REQUESTS_CA_BUNDLE",
        "CURL_CA_BUNDLE",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
    ):
        env.pop(var, None)
    env["NO_PROXY"] = "localhost,127.0.0.1"
    if openssl_conf_path is not None:
        env["OPENSSL_CONF"] = str(openssl_conf_path)
    else:
        env.pop("OPENSSL_CONF", None)

    return subprocess.run(
        [sys.executable, "-c", _REST_MLKEM1024_PROBE_SCRIPT],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_pqc_grpc(intercepted_echo_grpc):
    """Verifies that the gRPC client library negotiates post-quantum MLKEM with Showcase server."""
    # TODO(https://github.com/googleapis/google-cloud-python/issues/17752):
    # Remove this check once grpcio >= 1.83.0 is enforced across all client libraries.
    if Version(grpc.__version__) < Version("1.83.0"):
        pytest.skip(
            f"gRPC PQC negotiation requires grpcio >= 1.83.0 (current: {grpc.__version__})"
        )

    client, interceptor = intercepted_echo_grpc
    response = client.echo(
        request=showcase.EchoRequest(content="Verify PQC connection.")
    )
    assert response.content == "Verify PQC connection."
    _verify_pqc_metadata(interceptor, "grpc")


def test_pqc_rest(intercepted_echo_rest):
    """Verifies that the REST client library negotiates post-quantum MLKEM with Showcase server."""
    client, interceptor = intercepted_echo_rest
    response = client.echo(
        request=showcase.EchoRequest(content="Verify PQC connection.")
    )
    assert response.content == "Verify PQC connection."
    _verify_pqc_metadata(interceptor, "rest")


@pytest.mark.asyncio
async def test_pqc_grpc_async(intercepted_echo_grpc_async):
    """Verifies that the async gRPC client library negotiates post-quantum MLKEM with Showcase server."""
    # TODO(https://github.com/googleapis/google-cloud-python/issues/17752):
    # Remove this check once grpcio >= 1.83.0 is enforced across all client libraries.
    if Version(grpc.__version__) < Version("1.83.0"):
        pytest.skip(
            f"gRPC PQC negotiation requires grpcio >= 1.83.0 (current: {grpc.__version__})"
        )

    client, interceptor = intercepted_echo_grpc_async
    response = await client.echo(
        request=showcase.EchoRequest(content="Verify PQC connection.")
    )
    assert response.content == "Verify PQC connection."
    _verify_pqc_metadata(interceptor, "grpc_asyncio")


# Note: Pure ML-KEM-1024 (0x0202) opt-in is currently tested for HTTP/REST only.
# Python gRPC (grpcio) is blocked upstream in https://github.com/grpc/grpc/issues/42902
# because grpcio Cython bindings do not expose
# grpc_tls_credentials_options_set_key_exchange_groups / GRPC_TLS_GROUP_MLKEM1024,
# and bundled BoringSSL wheels ignore OPENSSL_CONF.


@pytest.mark.skipif(
    ssl.OPENSSL_VERSION_INFO < (3, 5, 0),
    reason=f"ML-KEM-1024 requires OpenSSL >= 3.5.0 (current: {ssl.OPENSSL_VERSION})",
)
def test_pqc_rest_mlkem1024_default_rejected(mlkem1024_showcase_server):
    """Verifies an unconfigured REST client fails handshake against a 0x0202-only server."""
    host, ca_cert_path = mlkem1024_showcase_server
    result = _run_rest_mlkem1024_probe(host, ca_cert_path, openssl_conf_path=None)

    assert result.returncode != 0, (
        "Expected unconfigured default REST client to fail TLS handshake against "
        f"ML-KEM-1024-only server, but it succeeded: {result.stdout}"
    )
    stderr_lower = result.stderr.lower()
    assert "certificate_verify_failed" not in stderr_lower, (
        f"Expected TLS handshake failure (not cert verification error), got: {result.stderr}"
    )
    assert (
        "handshake failure" in stderr_lower
        or "alert" in stderr_lower
        or "illegal parameter" in stderr_lower
    ), f"Expected TLS handshake failure in stderr, got: {result.stderr}"


@pytest.mark.skipif(
    ssl.OPENSSL_VERSION_INFO < (3, 5, 0),
    reason=f"ML-KEM-1024 requires OpenSSL >= 3.5.0 (current: {ssl.OPENSSL_VERSION})",
)
def test_pqc_rest_mlkem1024_opt_in(mlkem1024_showcase_server, tmp_path):
    """Verifies REST client negotiates ML-KEM-1024 (0x0202) when opted in via OPENSSL_CONF."""
    host, ca_cert_path = mlkem1024_showcase_server
    openssl_conf = tmp_path / "openssl_mlkem1024.cnf"
    openssl_conf.write_text(OPENSSL_MLKEM1024_CONF, encoding="utf-8")

    result = _run_rest_mlkem1024_probe(
        host, ca_cert_path, openssl_conf_path=openssl_conf
    )
    assert result.returncode == 0, (
        f"ML-KEM-1024 REST opt-in probe failed (rc={result.returncode}):\n"
        f"stdout: {result.stdout}\nstderr: {result.stderr}"
    )

    payload = json.loads(result.stdout)
    assert payload["content"] == "Verify ML-KEM-1024 connection."
    assert payload["x-showcase-tls-group"] == "MLKEM1024", (
        f"Expected negotiated TLS group MLKEM1024, got: {payload['x-showcase-tls-group']}"
    )
    supported_groups = payload["x-showcase-tls-client-supported-groups"] or ""
    assert "MLKEM1024" in supported_groups, (
        f"Expected MLKEM1024 in client supported groups, got: {supported_groups}"
    )

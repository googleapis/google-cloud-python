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

import os
import shutil
import socket
import ssl
import subprocess
import tempfile
import time
from pathlib import Path

import grpc
import pytest
import requests
from google import showcase
from google.auth import credentials as ga_credentials
from google.showcase import EchoClient
from google.showcase_v1beta1.services.echo.transports import EchoRestInterceptor
from packaging.version import InvalidVersion, Version

_MIN_MLKEM1024_SHOWCASE_VERSION = Version("0.45.0")


class _EchoRestMetadataInterceptor(EchoRestInterceptor):
    def __init__(self):
        self.response_metadata = []

    def post_echo_with_metadata(self, response, metadata):
        self.response_metadata = list(metadata)
        return response, metadata


@pytest.fixture(scope="module", autouse=True)
def require_tls(request):
    use_tls = request.config.getoption("--tls") or request.config.getoption("--mtls")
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
        return "-----END CERTIFICATE-----" in ca_cert_path.read_text(encoding="utf-8")
    except OSError:
        return False


def _openssl_conf_enables_mlkem1024():
    """Returns True if OPENSSL_CONF points to a config that opts into MLKEM1024."""
    conf_path = os.environ.get("OPENSSL_CONF")
    if not conf_path:
        return False
    try:
        return "MLKEM1024" in Path(conf_path).read_text(encoding="utf-8")
    except OSError:
        return False


def _resolve_showcase_binary():
    """Locates a gapic-showcase >= 0.45.0 binary (required for ML-KEM-1024 / 0x0202)."""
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
                [candidate, "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if (
                result.returncode == 0
                and Version(result.stdout.strip()) >= _MIN_MLKEM1024_SHOWCASE_VERSION
            ):
                return candidate
        except (OSError, subprocess.SubprocessError, InvalidVersion):
            continue

    return None


@pytest.fixture(scope="module")
def mlkem1024_showcase_server(require_tls):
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


def _build_mlkem1024_rest_client(host, ca_cert_path):
    """Builds a REST EchoClient trusting only the isolated Showcase Auto-TLS CA."""
    interceptor = _EchoRestMetadataInterceptor()
    transport_cls = EchoClient.get_transport_class("rest")
    transport = transport_cls(
        credentials=ga_credentials.AnonymousCredentials(),
        host=host,
        url_scheme="https",
        interceptor=interceptor,
    )
    transport._session.trust_env = False
    transport._session.verify = ca_cert_path
    return EchoClient(transport=transport), interceptor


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
@pytest.mark.skipif(
    _openssl_conf_enables_mlkem1024(),
    reason="Requires default OpenSSL config without MLKEM1024 opt-in.",
)
def test_pqc_rest_mlkem1024_default_rejected(mlkem1024_showcase_server):
    """Verifies an unconfigured REST client fails handshake against a 0x0202-only server."""
    host, ca_cert_path = mlkem1024_showcase_server
    client, _ = _build_mlkem1024_rest_client(host, ca_cert_path)

    with pytest.raises(requests.exceptions.SSLError) as exc_info:
        client.echo(
            request=showcase.EchoRequest(content="Verify ML-KEM-1024 rejection.")
        )

    err_lower = str(exc_info.value).lower()
    assert "certificate_verify_failed" not in err_lower, (
        f"Expected TLS handshake failure (not cert verification error), got: {exc_info.value}"
    )
    assert (
        "handshake failure" in err_lower
        or "alert" in err_lower
        or "illegal parameter" in err_lower
    ), f"Expected TLS handshake failure, got: {exc_info.value}"


@pytest.mark.skipif(
    ssl.OPENSSL_VERSION_INFO < (3, 5, 0),
    reason=f"ML-KEM-1024 requires OpenSSL >= 3.5.0 (current: {ssl.OPENSSL_VERSION})",
)
@pytest.mark.skipif(
    not _openssl_conf_enables_mlkem1024(),
    reason="Requires OPENSSL_CONF enabling MLKEM1024 (run via nox -s showcase_pqc).",
)
def test_pqc_rest_mlkem1024_opt_in(mlkem1024_showcase_server):
    """Verifies REST client negotiates ML-KEM-1024 (0x0202) when opted in via OPENSSL_CONF."""
    host, ca_cert_path = mlkem1024_showcase_server
    client, interceptor = _build_mlkem1024_rest_client(host, ca_cert_path)

    response = client.echo(
        request=showcase.EchoRequest(content="Verify ML-KEM-1024 connection.")
    )
    assert response.content == "Verify ML-KEM-1024 connection."

    headers = {key.lower(): value for key, value in interceptor.response_metadata}
    negotiated_group = headers.get("x-showcase-tls-group")
    supported_groups = headers.get("x-showcase-tls-client-supported-groups") or ""
    assert negotiated_group == "MLKEM1024", (
        f"Expected negotiated TLS group MLKEM1024, got: {negotiated_group}"
    )
    assert "MLKEM1024" in supported_groups, (
        f"Expected MLKEM1024 in client supported groups, got: {supported_groups}"
    )

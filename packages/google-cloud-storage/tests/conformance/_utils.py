import os
import subprocess
import time
import traceback
from typing import Optional, Tuple

import requests

DEFAULT_TESTBENCH_IMAGE = (
    "gcr.io/cloud-devrel-public-resources/storage-testbench:latest"
)
TESTBENCH_DOCKER_NETWORK_ENV = "STORAGE_TESTBENCH_DOCKER_NETWORK"


def pull_testbench(image: str = DEFAULT_TESTBENCH_IMAGE) -> None:
    """Pull the storage-testbench Docker image."""
    subprocess.run(["docker", "pull", image], check=True)


def _get_published_http_port(container_name: str) -> int:
    result = subprocess.run(
        ["docker", "port", container_name, "9000/tcp"],
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    lines = result.stdout.strip().splitlines()
    if not lines:
        raise RuntimeError(f"No published ports found for {container_name}")
    return int(lines[0].rsplit(":", 1)[-1])


def stop_testbench(container_name: str) -> None:
    """Force-remove a running storage-testbench container, ignoring errors."""
    try:
        subprocess.run(
            ["docker", "rm", "-f", container_name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        pass


def start_testbench(
    container_name: str,
    host_http_port: int,
    host_grpc_port: Optional[int] = None,
    image: str = DEFAULT_TESTBENCH_IMAGE,
    ready_timeout: float = 30.0,
    pull: bool = True,
    docker_network: Optional[str] = None,
) -> Tuple[str, Optional[str]]:
    """Pull and start storage-testbench, returning (http_endpoint, grpc_endpoint).

    When ``docker_network`` is provided or ``STORAGE_TESTBENCH_DOCKER_NETWORK``
    is set (e.g. ``cloudbuild`` when running inside a container on a shared
    Docker network), attaches the testbench to that network and returns
    container-DNS endpoints; otherwise publishes host ports on localhost
    (passing ``host_http_port=0`` lets Docker allocate an ephemeral localhost
    port).
    """
    if pull:
        pull_testbench(image)
    stop_testbench(container_name)

    network = (
        docker_network
        if docker_network is not None
        else os.environ.get(TESTBENCH_DOCKER_NETWORK_ENV, "")
    ).strip() or None
    if network:
        cmd = [
            "docker",
            "run",
            "--rm",
            "-d",
            "--name",
            container_name,
            "--network",
            network,
            image,
        ]
        http_endpoint = f"http://{container_name}:9000"
        grpc_endpoint = (
            f"{container_name}:{host_grpc_port}" if host_grpc_port is not None else None
        )
    else:
        port_binding = (
            "127.0.0.1::9000" if host_http_port == 0 else f"{host_http_port}:9000"
        )
        cmd = [
            "docker",
            "run",
            "--rm",
            "-d",
            "--name",
            container_name,
            "-p",
            port_binding,
        ]
        if host_grpc_port is not None:
            cmd.extend(["-p", f"{host_grpc_port}:{host_grpc_port}"])
        cmd.append(image)
        http_endpoint = f"http://localhost:{host_http_port}"
        grpc_endpoint = (
            f"localhost:{host_grpc_port}" if host_grpc_port is not None else None
        )

    subprocess.run(cmd, check=True)
    if not network and host_http_port == 0:
        published_port = _get_published_http_port(container_name)
        http_endpoint = f"http://localhost:{published_port}"

    deadline = time.time() + ready_timeout
    last_err = None
    while time.time() < deadline:
        try:
            requests.get(f"{http_endpoint}/", timeout=2)
            return http_endpoint, grpc_endpoint
        except requests.exceptions.RequestException as exc:
            last_err = exc
            time.sleep(0.5)

    stop_testbench(container_name)
    raise RuntimeError(
        f"storage-testbench ({container_name}) did not become ready at "
        f"{http_endpoint} within {ready_timeout}s: {last_err}"
    )


def start_grpc_server(grpc_endpoint, http_endpoint):
    """Starts the testbench gRPC server if it's not already running.

    this essentially makes -

    `curl -s --retry 5 --retry-max-time 40 "http://localhost:9000/start_grpc?port=8888"`
    """
    start_time = time.time()
    max_time = 40
    retries = 5
    port = grpc_endpoint.split(":")[-1]
    url = f"{http_endpoint}/start_grpc?port={port}"

    for i in range(retries):
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return
        except requests.exceptions.RequestException:
            print("Failed to create grpc server", traceback.format_exc())
            raise

        elapsed_time = time.time() - start_time
        if elapsed_time >= max_time:
            raise RuntimeError("Failed to start gRPC server within the time limit.")

        # backoff
        time.sleep(1)

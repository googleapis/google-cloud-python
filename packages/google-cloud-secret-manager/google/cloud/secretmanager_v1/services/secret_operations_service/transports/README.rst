
transport inheritance structure
_______________________________

``SecretOperationsServiceTransport`` is the ABC for all transports.

- public child ``SecretOperationsServiceGrpcTransport`` for sync gRPC transport (defined in ``grpc.py``).
- public child ``SecretOperationsServiceGrpcAsyncIOTransport`` for async gRPC transport (defined in ``grpc_asyncio.py``).
- private child ``_BaseSecretOperationsServiceRestTransport`` for base REST transport with inner classes ``_BaseMETHOD`` (defined in ``rest_base.py``).
- public child ``SecretOperationsServiceRestTransport`` for sync REST transport with inner classes ``METHOD`` derived from the parent's corresponding ``_BaseMETHOD`` classes (defined in ``rest.py``).

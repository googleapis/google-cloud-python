
transport inheritance structure
_______________________________

``NetworkLocationBindingsTransport`` is the ABC for all transports.

- public child ``NetworkLocationBindingsGrpcTransport`` for sync gRPC transport (defined in ``grpc.py``).
- public child ``NetworkLocationBindingsGrpcAsyncIOTransport`` for async gRPC transport (defined in ``grpc_asyncio.py``).
- private child ``_BaseNetworkLocationBindingsRestTransport`` for base REST transport with inner classes ``_BaseMETHOD`` (defined in ``rest_base.py``).
- public child ``NetworkLocationBindingsRestTransport`` for sync REST transport with inner classes ``METHOD`` derived from the parent's corresponding ``_BaseMETHOD`` classes (defined in ``rest.py``).

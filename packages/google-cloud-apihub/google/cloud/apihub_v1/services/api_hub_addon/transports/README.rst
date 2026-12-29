
transport inheritance structure
_______________________________

``ApiHubAddonTransport`` is the ABC for all transports.

- public child ``ApiHubAddonGrpcTransport`` for sync gRPC transport (defined in ``grpc.py``).
- public child ``ApiHubAddonGrpcAsyncIOTransport`` for async gRPC transport (defined in ``grpc_asyncio.py``).
- private child ``_BaseApiHubAddonRestTransport`` for base REST transport with inner classes ``_BaseMETHOD`` (defined in ``rest_base.py``).
- public child ``ApiHubAddonRestTransport`` for sync REST transport with inner classes ``METHOD`` derived from the parent's corresponding ``_BaseMETHOD`` classes (defined in ``rest.py``).

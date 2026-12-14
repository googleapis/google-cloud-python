
transport inheritance structure
_______________________________

``FolderRolloutsTransport`` is the ABC for all transports.

- public child ``FolderRolloutsGrpcTransport`` for sync gRPC transport (defined in ``grpc.py``).
- public child ``FolderRolloutsGrpcAsyncIOTransport`` for async gRPC transport (defined in ``grpc_asyncio.py``).
- private child ``_BaseFolderRolloutsRestTransport`` for base REST transport with inner classes ``_BaseMETHOD`` (defined in ``rest_base.py``).
- public child ``FolderRolloutsRestTransport`` for sync REST transport with inner classes ``METHOD`` derived from the parent's corresponding ``_BaseMETHOD`` classes (defined in ``rest.py``).

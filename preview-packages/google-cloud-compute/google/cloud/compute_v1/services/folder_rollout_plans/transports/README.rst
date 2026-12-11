
transport inheritance structure
_______________________________

``FolderRolloutPlansTransport`` is the ABC for all transports.

- public child ``FolderRolloutPlansGrpcTransport`` for sync gRPC transport (defined in ``grpc.py``).
- public child ``FolderRolloutPlansGrpcAsyncIOTransport`` for async gRPC transport (defined in ``grpc_asyncio.py``).
- private child ``_BaseFolderRolloutPlansRestTransport`` for base REST transport with inner classes ``_BaseMETHOD`` (defined in ``rest_base.py``).
- public child ``FolderRolloutPlansRestTransport`` for sync REST transport with inner classes ``METHOD`` derived from the parent's corresponding ``_BaseMETHOD`` classes (defined in ``rest.py``).

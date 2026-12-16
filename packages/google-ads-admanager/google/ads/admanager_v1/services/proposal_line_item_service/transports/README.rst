
transport inheritance structure
_______________________________

``ProposalLineItemServiceTransport`` is the ABC for all transports.

- public child ``ProposalLineItemServiceGrpcTransport`` for sync gRPC transport (defined in ``grpc.py``).
- public child ``ProposalLineItemServiceGrpcAsyncIOTransport`` for async gRPC transport (defined in ``grpc_asyncio.py``).
- private child ``_BaseProposalLineItemServiceRestTransport`` for base REST transport with inner classes ``_BaseMETHOD`` (defined in ``rest_base.py``).
- public child ``ProposalLineItemServiceRestTransport`` for sync REST transport with inner classes ``METHOD`` derived from the parent's corresponding ``_BaseMETHOD`` classes (defined in ``rest.py``).

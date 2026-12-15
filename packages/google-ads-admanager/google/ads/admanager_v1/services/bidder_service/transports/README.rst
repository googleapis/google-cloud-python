
transport inheritance structure
_______________________________

``BidderServiceTransport`` is the ABC for all transports.

- public child ``BidderServiceGrpcTransport`` for sync gRPC transport (defined in ``grpc.py``).
- public child ``BidderServiceGrpcAsyncIOTransport`` for async gRPC transport (defined in ``grpc_asyncio.py``).
- private child ``_BaseBidderServiceRestTransport`` for base REST transport with inner classes ``_BaseMETHOD`` (defined in ``rest_base.py``).
- public child ``BidderServiceRestTransport`` for sync REST transport with inner classes ``METHOD`` derived from the parent's corresponding ``_BaseMETHOD`` classes (defined in ``rest.py``).

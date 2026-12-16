
transport inheritance structure
_______________________________

``ExchangeBrandServiceTransport`` is the ABC for all transports.

- public child ``ExchangeBrandServiceGrpcTransport`` for sync gRPC transport (defined in ``grpc.py``).
- public child ``ExchangeBrandServiceGrpcAsyncIOTransport`` for async gRPC transport (defined in ``grpc_asyncio.py``).
- private child ``_BaseExchangeBrandServiceRestTransport`` for base REST transport with inner classes ``_BaseMETHOD`` (defined in ``rest_base.py``).
- public child ``ExchangeBrandServiceRestTransport`` for sync REST transport with inner classes ``METHOD`` derived from the parent's corresponding ``_BaseMETHOD`` classes (defined in ``rest.py``).

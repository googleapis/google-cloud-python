
transport inheritance structure
_______________________________

``FeaturedContentRuleServiceTransport`` is the ABC for all transports.

- public child ``FeaturedContentRuleServiceGrpcTransport`` for sync gRPC transport (defined in ``grpc.py``).
- public child ``FeaturedContentRuleServiceGrpcAsyncIOTransport`` for async gRPC transport (defined in ``grpc_asyncio.py``).
- private child ``_BaseFeaturedContentRuleServiceRestTransport`` for base REST transport with inner classes ``_BaseMETHOD`` (defined in ``rest_base.py``).
- public child ``FeaturedContentRuleServiceRestTransport`` for sync REST transport with inner classes ``METHOD`` derived from the parent's corresponding ``_BaseMETHOD`` classes (defined in ``rest.py``).

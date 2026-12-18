
transport inheritance structure
_______________________________

``PricingRuleServiceTransport`` is the ABC for all transports.

- public child ``PricingRuleServiceGrpcTransport`` for sync gRPC transport (defined in ``grpc.py``).
- public child ``PricingRuleServiceGrpcAsyncIOTransport`` for async gRPC transport (defined in ``grpc_asyncio.py``).
- private child ``_BasePricingRuleServiceRestTransport`` for base REST transport with inner classes ``_BaseMETHOD`` (defined in ``rest_base.py``).
- public child ``PricingRuleServiceRestTransport`` for sync REST transport with inner classes ``METHOD`` derived from the parent's corresponding ``_BaseMETHOD`` classes (defined in ``rest.py``).

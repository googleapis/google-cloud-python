
transport inheritance structure
_______________________________

``AgentRegistryEndpointTransport`` is the ABC for all transports.

- public child ``AgentRegistryEndpointGrpcTransport`` for sync gRPC transport (defined in ``grpc.py``).
- public child ``AgentRegistryEndpointGrpcAsyncIOTransport`` for async gRPC transport (defined in ``grpc_asyncio.py``).
- private child ``_BaseAgentRegistryEndpointRestTransport`` for base REST transport with inner classes ``_BaseMETHOD`` (defined in ``rest_base.py``).
- public child ``AgentRegistryEndpointRestTransport`` for sync REST transport with inner classes ``METHOD`` derived from the parent's corresponding ``_BaseMETHOD`` classes (defined in ``rest.py``).

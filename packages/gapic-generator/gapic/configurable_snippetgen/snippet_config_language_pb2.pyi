# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
from google.protobuf import descriptor_pb2 as _descriptor_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class GeneratorOutputLanguage(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    GENERATOR_OUTPUT_LANGUAGE_UNSPECIFIED: _ClassVar[GeneratorOutputLanguage]
    C_PLUS_PLUS: _ClassVar[GeneratorOutputLanguage]
    C_SHARP: _ClassVar[GeneratorOutputLanguage]
    GO: _ClassVar[GeneratorOutputLanguage]
    JAVA: _ClassVar[GeneratorOutputLanguage]
    JAVASCRIPT: _ClassVar[GeneratorOutputLanguage]
    PHP: _ClassVar[GeneratorOutputLanguage]
    PYTHON: _ClassVar[GeneratorOutputLanguage]
    RUBY: _ClassVar[GeneratorOutputLanguage]
GENERATOR_OUTPUT_LANGUAGE_UNSPECIFIED: GeneratorOutputLanguage
C_PLUS_PLUS: GeneratorOutputLanguage
C_SHARP: GeneratorOutputLanguage
GO: GeneratorOutputLanguage
JAVA: GeneratorOutputLanguage
JAVASCRIPT: GeneratorOutputLanguage
PHP: GeneratorOutputLanguage
PYTHON: GeneratorOutputLanguage
RUBY: GeneratorOutputLanguage

class SnippetConfig(_message.Message):
    __slots__ = ("metadata", "rpc", "signature", "snippet")
    METADATA_FIELD_NUMBER: _ClassVar[int]
    RPC_FIELD_NUMBER: _ClassVar[int]
    SIGNATURE_FIELD_NUMBER: _ClassVar[int]
    SNIPPET_FIELD_NUMBER: _ClassVar[int]
    metadata: SnippetConfigMetadata
    rpc: Rpc
    signature: SnippetSignature
    snippet: Snippet
    def __init__(self, metadata: _Optional[_Union[SnippetConfigMetadata, _Mapping]] = ..., rpc: _Optional[_Union[Rpc, _Mapping]] = ..., signature: _Optional[_Union[SnippetSignature, _Mapping]] = ..., snippet: _Optional[_Union[Snippet, _Mapping]] = ...) -> None: ...

class SnippetConfigMetadata(_message.Message):
    __slots__ = ("skipped", "skipped_languages", "config_id", "snippet_name", "snippet_description")
    SKIPPED_FIELD_NUMBER: _ClassVar[int]
    SKIPPED_LANGUAGES_FIELD_NUMBER: _ClassVar[int]
    CONFIG_ID_FIELD_NUMBER: _ClassVar[int]
    SNIPPET_NAME_FIELD_NUMBER: _ClassVar[int]
    SNIPPET_DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    skipped: bool
    skipped_languages: _containers.RepeatedScalarFieldContainer[GeneratorOutputLanguage]
    config_id: str
    snippet_name: str
    snippet_description: str
    def __init__(self, skipped: _Optional[bool] = ..., skipped_languages: _Optional[_Iterable[_Union[GeneratorOutputLanguage, str]]] = ..., config_id: _Optional[str] = ..., snippet_name: _Optional[str] = ..., snippet_description: _Optional[str] = ...) -> None: ...

class Rpc(_message.Message):
    __slots__ = ("proto_package", "api_version", "service_name", "rpc_name")
    PROTO_PACKAGE_FIELD_NUMBER: _ClassVar[int]
    API_VERSION_FIELD_NUMBER: _ClassVar[int]
    SERVICE_NAME_FIELD_NUMBER: _ClassVar[int]
    RPC_NAME_FIELD_NUMBER: _ClassVar[int]
    proto_package: str
    api_version: _containers.RepeatedScalarFieldContainer[str]
    service_name: str
    rpc_name: str
    def __init__(self, proto_package: _Optional[str] = ..., api_version: _Optional[_Iterable[str]] = ..., service_name: _Optional[str] = ..., rpc_name: _Optional[str] = ...) -> None: ...

class SnippetSignature(_message.Message):
    __slots__ = ("snippet_method_name", "return_type", "sync_preference", "parameters")
    class SyncPreference(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        LANGUAGE_PREFERRED: _ClassVar[SnippetSignature.SyncPreference]
        PREFER_ASYNC: _ClassVar[SnippetSignature.SyncPreference]
        PREFER_SYNC: _ClassVar[SnippetSignature.SyncPreference]
        BOTH: _ClassVar[SnippetSignature.SyncPreference]
    LANGUAGE_PREFERRED: SnippetSignature.SyncPreference
    PREFER_ASYNC: SnippetSignature.SyncPreference
    PREFER_SYNC: SnippetSignature.SyncPreference
    BOTH: SnippetSignature.SyncPreference
    SNIPPET_METHOD_NAME_FIELD_NUMBER: _ClassVar[int]
    RETURN_TYPE_FIELD_NUMBER: _ClassVar[int]
    SYNC_PREFERENCE_FIELD_NUMBER: _ClassVar[int]
    PARAMETERS_FIELD_NUMBER: _ClassVar[int]
    snippet_method_name: str
    return_type: Type
    sync_preference: SnippetSignature.SyncPreference
    parameters: _containers.RepeatedCompositeFieldContainer[Statement.Declaration]
    def __init__(self, snippet_method_name: _Optional[str] = ..., return_type: _Optional[_Union[Type, _Mapping]] = ..., sync_preference: _Optional[_Union[SnippetSignature.SyncPreference, str]] = ..., parameters: _Optional[_Iterable[_Union[Statement.Declaration, _Mapping]]] = ...) -> None: ...

class Snippet(_message.Message):
    __slots__ = ("service_client_initialization", "standard", "paginated", "lro", "client_streaming", "server_streaming", "bidi_streaming", "final_statements")
    class ClientInitialization(_message.Message):
        __slots__ = ("pre_client_initialization", "custom_service_endpoint")
        class ServiceEndpoint(_message.Message):
            __slots__ = ("schema", "host", "region", "port")
            class ServiceEndpointSchema(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
                __slots__ = ()
                LANGUAGE_DEFAULT: _ClassVar[Snippet.ClientInitialization.ServiceEndpoint.ServiceEndpointSchema]
                HTTPS: _ClassVar[Snippet.ClientInitialization.ServiceEndpoint.ServiceEndpointSchema]
                HTTP: _ClassVar[Snippet.ClientInitialization.ServiceEndpoint.ServiceEndpointSchema]
            LANGUAGE_DEFAULT: Snippet.ClientInitialization.ServiceEndpoint.ServiceEndpointSchema
            HTTPS: Snippet.ClientInitialization.ServiceEndpoint.ServiceEndpointSchema
            HTTP: Snippet.ClientInitialization.ServiceEndpoint.ServiceEndpointSchema
            SCHEMA_FIELD_NUMBER: _ClassVar[int]
            HOST_FIELD_NUMBER: _ClassVar[int]
            REGION_FIELD_NUMBER: _ClassVar[int]
            PORT_FIELD_NUMBER: _ClassVar[int]
            schema: Snippet.ClientInitialization.ServiceEndpoint.ServiceEndpointSchema
            host: str
            region: str
            port: int
            def __init__(self, schema: _Optional[_Union[Snippet.ClientInitialization.ServiceEndpoint.ServiceEndpointSchema, str]] = ..., host: _Optional[str] = ..., region: _Optional[str] = ..., port: _Optional[int] = ...) -> None: ...
        PRE_CLIENT_INITIALIZATION_FIELD_NUMBER: _ClassVar[int]
        CUSTOM_SERVICE_ENDPOINT_FIELD_NUMBER: _ClassVar[int]
        pre_client_initialization: _containers.RepeatedCompositeFieldContainer[Statement]
        custom_service_endpoint: Snippet.ClientInitialization.ServiceEndpoint
        def __init__(self, pre_client_initialization: _Optional[_Iterable[_Union[Statement, _Mapping]]] = ..., custom_service_endpoint: _Optional[_Union[Snippet.ClientInitialization.ServiceEndpoint, _Mapping]] = ...) -> None: ...
    class Standard(_message.Message):
        __slots__ = ("request_initialization", "call", "response_handling")
        REQUEST_INITIALIZATION_FIELD_NUMBER: _ClassVar[int]
        CALL_FIELD_NUMBER: _ClassVar[int]
        RESPONSE_HANDLING_FIELD_NUMBER: _ClassVar[int]
        request_initialization: Snippet.SimpleRequestInitialization
        call: Snippet.ClientCall
        response_handling: Snippet.SimpleResponseHandling
        def __init__(self, request_initialization: _Optional[_Union[Snippet.SimpleRequestInitialization, _Mapping]] = ..., call: _Optional[_Union[Snippet.ClientCall, _Mapping]] = ..., response_handling: _Optional[_Union[Snippet.SimpleResponseHandling, _Mapping]] = ...) -> None: ...
    class Paginated(_message.Message):
        __slots__ = ("request_initialization", "paginated_call", "paginated_handling")
        REQUEST_INITIALIZATION_FIELD_NUMBER: _ClassVar[int]
        PAGINATED_CALL_FIELD_NUMBER: _ClassVar[int]
        PAGINATED_HANDLING_FIELD_NUMBER: _ClassVar[int]
        request_initialization: Snippet.SimpleRequestInitialization
        paginated_call: Snippet.ClientCall
        paginated_handling: Snippet.PaginatedResponseHandling
        def __init__(self, request_initialization: _Optional[_Union[Snippet.SimpleRequestInitialization, _Mapping]] = ..., paginated_call: _Optional[_Union[Snippet.ClientCall, _Mapping]] = ..., paginated_handling: _Optional[_Union[Snippet.PaginatedResponseHandling, _Mapping]] = ...) -> None: ...
    class Lro(_message.Message):
        __slots__ = ("request_initialization", "call", "lro_handling")
        REQUEST_INITIALIZATION_FIELD_NUMBER: _ClassVar[int]
        CALL_FIELD_NUMBER: _ClassVar[int]
        LRO_HANDLING_FIELD_NUMBER: _ClassVar[int]
        request_initialization: Snippet.SimpleRequestInitialization
        call: Snippet.ClientCall
        lro_handling: Snippet.LroResponseHandling
        def __init__(self, request_initialization: _Optional[_Union[Snippet.SimpleRequestInitialization, _Mapping]] = ..., call: _Optional[_Union[Snippet.ClientCall, _Mapping]] = ..., lro_handling: _Optional[_Union[Snippet.LroResponseHandling, _Mapping]] = ...) -> None: ...
    class ClientStreaming(_message.Message):
        __slots__ = ("initialization_call", "client_stream_name", "request_initialization", "response_handling")
        INITIALIZATION_CALL_FIELD_NUMBER: _ClassVar[int]
        CLIENT_STREAM_NAME_FIELD_NUMBER: _ClassVar[int]
        REQUEST_INITIALIZATION_FIELD_NUMBER: _ClassVar[int]
        RESPONSE_HANDLING_FIELD_NUMBER: _ClassVar[int]
        initialization_call: Snippet.ClientCall
        client_stream_name: str
        request_initialization: Snippet.StreamingRequestInitialization
        response_handling: Snippet.SimpleResponseHandling
        def __init__(self, initialization_call: _Optional[_Union[Snippet.ClientCall, _Mapping]] = ..., client_stream_name: _Optional[str] = ..., request_initialization: _Optional[_Union[Snippet.StreamingRequestInitialization, _Mapping]] = ..., response_handling: _Optional[_Union[Snippet.SimpleResponseHandling, _Mapping]] = ...) -> None: ...
    class ServerStreaming(_message.Message):
        __slots__ = ("request_initialization", "initialization_call", "server_stream_name", "response_handling")
        REQUEST_INITIALIZATION_FIELD_NUMBER: _ClassVar[int]
        INITIALIZATION_CALL_FIELD_NUMBER: _ClassVar[int]
        SERVER_STREAM_NAME_FIELD_NUMBER: _ClassVar[int]
        RESPONSE_HANDLING_FIELD_NUMBER: _ClassVar[int]
        request_initialization: Snippet.SimpleRequestInitialization
        initialization_call: Snippet.ClientCall
        server_stream_name: str
        response_handling: Snippet.StreamingResponseHandling
        def __init__(self, request_initialization: _Optional[_Union[Snippet.SimpleRequestInitialization, _Mapping]] = ..., initialization_call: _Optional[_Union[Snippet.ClientCall, _Mapping]] = ..., server_stream_name: _Optional[str] = ..., response_handling: _Optional[_Union[Snippet.StreamingResponseHandling, _Mapping]] = ...) -> None: ...
    class BidiStreaming(_message.Message):
        __slots__ = ("initialization_call", "client_stream_name", "request_initialization", "server_stream_name", "response_handling")
        INITIALIZATION_CALL_FIELD_NUMBER: _ClassVar[int]
        CLIENT_STREAM_NAME_FIELD_NUMBER: _ClassVar[int]
        REQUEST_INITIALIZATION_FIELD_NUMBER: _ClassVar[int]
        SERVER_STREAM_NAME_FIELD_NUMBER: _ClassVar[int]
        RESPONSE_HANDLING_FIELD_NUMBER: _ClassVar[int]
        initialization_call: Snippet.ClientCall
        client_stream_name: str
        request_initialization: Snippet.StreamingRequestInitialization
        server_stream_name: str
        response_handling: Snippet.StreamingResponseHandling
        def __init__(self, initialization_call: _Optional[_Union[Snippet.ClientCall, _Mapping]] = ..., client_stream_name: _Optional[str] = ..., request_initialization: _Optional[_Union[Snippet.StreamingRequestInitialization, _Mapping]] = ..., server_stream_name: _Optional[str] = ..., response_handling: _Optional[_Union[Snippet.StreamingResponseHandling, _Mapping]] = ...) -> None: ...
    class ClientCall(_message.Message):
        __slots__ = ("pre_call",)
        PRE_CALL_FIELD_NUMBER: _ClassVar[int]
        pre_call: _containers.RepeatedCompositeFieldContainer[Statement]
        def __init__(self, pre_call: _Optional[_Iterable[_Union[Statement, _Mapping]]] = ...) -> None: ...
    class SimpleRequestInitialization(_message.Message):
        __slots__ = ("pre_request_initialization", "request_value", "request_name")
        PRE_REQUEST_INITIALIZATION_FIELD_NUMBER: _ClassVar[int]
        REQUEST_VALUE_FIELD_NUMBER: _ClassVar[int]
        REQUEST_NAME_FIELD_NUMBER: _ClassVar[int]
        pre_request_initialization: _containers.RepeatedCompositeFieldContainer[Statement]
        request_value: Expression
        request_name: str
        def __init__(self, pre_request_initialization: _Optional[_Iterable[_Union[Statement, _Mapping]]] = ..., request_value: _Optional[_Union[Expression, _Mapping]] = ..., request_name: _Optional[str] = ...) -> None: ...
    class StreamingRequestInitialization(_message.Message):
        __slots__ = ("first_streaming_request", "iteration", "streaming_request")
        FIRST_STREAMING_REQUEST_FIELD_NUMBER: _ClassVar[int]
        ITERATION_FIELD_NUMBER: _ClassVar[int]
        STREAMING_REQUEST_FIELD_NUMBER: _ClassVar[int]
        first_streaming_request: Snippet.SimpleRequestInitialization
        iteration: Statement.Iteration
        streaming_request: Snippet.SimpleRequestInitialization
        def __init__(self, first_streaming_request: _Optional[_Union[Snippet.SimpleRequestInitialization, _Mapping]] = ..., iteration: _Optional[_Union[Statement.Iteration, _Mapping]] = ..., streaming_request: _Optional[_Union[Snippet.SimpleRequestInitialization, _Mapping]] = ...) -> None: ...
    class SimpleResponseHandling(_message.Message):
        __slots__ = ("response_name",)
        RESPONSE_NAME_FIELD_NUMBER: _ClassVar[int]
        response_name: str
        def __init__(self, response_name: _Optional[str] = ...) -> None: ...
    class PaginatedResponseHandling(_message.Message):
        __slots__ = ("response_name", "by_item", "by_page", "next_page_token")
        class ByItem(_message.Message):
            __slots__ = ("item_name", "per_item_statements")
            ITEM_NAME_FIELD_NUMBER: _ClassVar[int]
            PER_ITEM_STATEMENTS_FIELD_NUMBER: _ClassVar[int]
            item_name: str
            per_item_statements: _containers.RepeatedCompositeFieldContainer[Statement]
            def __init__(self, item_name: _Optional[str] = ..., per_item_statements: _Optional[_Iterable[_Union[Statement, _Mapping]]] = ...) -> None: ...
        class ByPage(_message.Message):
            __slots__ = ("page_name", "per_page_statements", "by_item")
            PAGE_NAME_FIELD_NUMBER: _ClassVar[int]
            PER_PAGE_STATEMENTS_FIELD_NUMBER: _ClassVar[int]
            BY_ITEM_FIELD_NUMBER: _ClassVar[int]
            page_name: str
            per_page_statements: _containers.RepeatedCompositeFieldContainer[Statement]
            by_item: Snippet.PaginatedResponseHandling.ByItem
            def __init__(self, page_name: _Optional[str] = ..., per_page_statements: _Optional[_Iterable[_Union[Statement, _Mapping]]] = ..., by_item: _Optional[_Union[Snippet.PaginatedResponseHandling.ByItem, _Mapping]] = ...) -> None: ...
        class NextPageToken(_message.Message):
            __slots__ = ("next_page_token_name", "explicit_page_size", "by_page")
            NEXT_PAGE_TOKEN_NAME_FIELD_NUMBER: _ClassVar[int]
            EXPLICIT_PAGE_SIZE_FIELD_NUMBER: _ClassVar[int]
            BY_PAGE_FIELD_NUMBER: _ClassVar[int]
            next_page_token_name: str
            explicit_page_size: Expression
            by_page: Snippet.PaginatedResponseHandling.ByPage
            def __init__(self, next_page_token_name: _Optional[str] = ..., explicit_page_size: _Optional[_Union[Expression, _Mapping]] = ..., by_page: _Optional[_Union[Snippet.PaginatedResponseHandling.ByPage, _Mapping]] = ...) -> None: ...
        RESPONSE_NAME_FIELD_NUMBER: _ClassVar[int]
        BY_ITEM_FIELD_NUMBER: _ClassVar[int]
        BY_PAGE_FIELD_NUMBER: _ClassVar[int]
        NEXT_PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
        response_name: str
        by_item: Snippet.PaginatedResponseHandling.ByItem
        by_page: Snippet.PaginatedResponseHandling.ByPage
        next_page_token: Snippet.PaginatedResponseHandling.NextPageToken
        def __init__(self, response_name: _Optional[str] = ..., by_item: _Optional[_Union[Snippet.PaginatedResponseHandling.ByItem, _Mapping]] = ..., by_page: _Optional[_Union[Snippet.PaginatedResponseHandling.ByPage, _Mapping]] = ..., next_page_token: _Optional[_Union[Snippet.PaginatedResponseHandling.NextPageToken, _Mapping]] = ...) -> None: ...
    class LroResponseHandling(_message.Message):
        __slots__ = ("response_name", "polling_type", "polling_response_name", "polling_call")
        class PollingType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
            __slots__ = ()
            UNTIL_COMPLETION: _ClassVar[Snippet.LroResponseHandling.PollingType]
            ONCE: _ClassVar[Snippet.LroResponseHandling.PollingType]
            NONE: _ClassVar[Snippet.LroResponseHandling.PollingType]
        UNTIL_COMPLETION: Snippet.LroResponseHandling.PollingType
        ONCE: Snippet.LroResponseHandling.PollingType
        NONE: Snippet.LroResponseHandling.PollingType
        RESPONSE_NAME_FIELD_NUMBER: _ClassVar[int]
        POLLING_TYPE_FIELD_NUMBER: _ClassVar[int]
        POLLING_RESPONSE_NAME_FIELD_NUMBER: _ClassVar[int]
        POLLING_CALL_FIELD_NUMBER: _ClassVar[int]
        response_name: str
        polling_type: Snippet.LroResponseHandling.PollingType
        polling_response_name: str
        polling_call: Snippet.ClientCall
        def __init__(self, response_name: _Optional[str] = ..., polling_type: _Optional[_Union[Snippet.LroResponseHandling.PollingType, str]] = ..., polling_response_name: _Optional[str] = ..., polling_call: _Optional[_Union[Snippet.ClientCall, _Mapping]] = ...) -> None: ...
    class StreamingResponseHandling(_message.Message):
        __slots__ = ("current_response_name", "per_stream_response_statements")
        CURRENT_RESPONSE_NAME_FIELD_NUMBER: _ClassVar[int]
        PER_STREAM_RESPONSE_STATEMENTS_FIELD_NUMBER: _ClassVar[int]
        current_response_name: str
        per_stream_response_statements: _containers.RepeatedCompositeFieldContainer[Statement]
        def __init__(self, current_response_name: _Optional[str] = ..., per_stream_response_statements: _Optional[_Iterable[_Union[Statement, _Mapping]]] = ...) -> None: ...
    SERVICE_CLIENT_INITIALIZATION_FIELD_NUMBER: _ClassVar[int]
    STANDARD_FIELD_NUMBER: _ClassVar[int]
    PAGINATED_FIELD_NUMBER: _ClassVar[int]
    LRO_FIELD_NUMBER: _ClassVar[int]
    CLIENT_STREAMING_FIELD_NUMBER: _ClassVar[int]
    SERVER_STREAMING_FIELD_NUMBER: _ClassVar[int]
    BIDI_STREAMING_FIELD_NUMBER: _ClassVar[int]
    FINAL_STATEMENTS_FIELD_NUMBER: _ClassVar[int]
    service_client_initialization: Snippet.ClientInitialization
    standard: Snippet.Standard
    paginated: Snippet.Paginated
    lro: Snippet.Lro
    client_streaming: Snippet.ClientStreaming
    server_streaming: Snippet.ServerStreaming
    bidi_streaming: Snippet.BidiStreaming
    final_statements: _containers.RepeatedCompositeFieldContainer[Statement]
    def __init__(self, service_client_initialization: _Optional[_Union[Snippet.ClientInitialization, _Mapping]] = ..., standard: _Optional[_Union[Snippet.Standard, _Mapping]] = ..., paginated: _Optional[_Union[Snippet.Paginated, _Mapping]] = ..., lro: _Optional[_Union[Snippet.Lro, _Mapping]] = ..., client_streaming: _Optional[_Union[Snippet.ClientStreaming, _Mapping]] = ..., server_streaming: _Optional[_Union[Snippet.ServerStreaming, _Mapping]] = ..., bidi_streaming: _Optional[_Union[Snippet.BidiStreaming, _Mapping]] = ..., final_statements: _Optional[_Iterable[_Union[Statement, _Mapping]]] = ...) -> None: ...

class Statement(_message.Message):
    __slots__ = ("declaration", "standard_output", "conditional", "iteration")
    class Declaration(_message.Message):
        __slots__ = ("type", "name", "value", "description")
        TYPE_FIELD_NUMBER: _ClassVar[int]
        NAME_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
        type: Type
        name: str
        value: Expression
        description: str
        def __init__(self, type: _Optional[_Union[Type, _Mapping]] = ..., name: _Optional[str] = ..., value: _Optional[_Union[Expression, _Mapping]] = ..., description: _Optional[str] = ...) -> None: ...
    class StandardOutput(_message.Message):
        __slots__ = ("value",)
        VALUE_FIELD_NUMBER: _ClassVar[int]
        value: Expression
        def __init__(self, value: _Optional[_Union[Expression, _Mapping]] = ...) -> None: ...
    class Return(_message.Message):
        __slots__ = ("result",)
        RESULT_FIELD_NUMBER: _ClassVar[int]
        result: Expression
        def __init__(self, result: _Optional[_Union[Expression, _Mapping]] = ...) -> None: ...
    class Conditional(_message.Message):
        __slots__ = ("condition", "on_true", "on_false")
        CONDITION_FIELD_NUMBER: _ClassVar[int]
        ON_TRUE_FIELD_NUMBER: _ClassVar[int]
        ON_FALSE_FIELD_NUMBER: _ClassVar[int]
        condition: Expression
        on_true: _containers.RepeatedCompositeFieldContainer[Statement]
        on_false: _containers.RepeatedCompositeFieldContainer[Statement]
        def __init__(self, condition: _Optional[_Union[Expression, _Mapping]] = ..., on_true: _Optional[_Iterable[_Union[Statement, _Mapping]]] = ..., on_false: _Optional[_Iterable[_Union[Statement, _Mapping]]] = ...) -> None: ...
    class Iteration(_message.Message):
        __slots__ = ("numeric_sequence_iteration", "repeated_iteration", "map_iteration", "bytes_iteration", "statements")
        class NumericSequenceIteration(_message.Message):
            __slots__ = ("start_at", "increment", "multiplier", "less_than_or_equal", "less_than", "greater_than_or_equal", "greater_than", "total_steps")
            START_AT_FIELD_NUMBER: _ClassVar[int]
            INCREMENT_FIELD_NUMBER: _ClassVar[int]
            MULTIPLIER_FIELD_NUMBER: _ClassVar[int]
            LESS_THAN_OR_EQUAL_FIELD_NUMBER: _ClassVar[int]
            LESS_THAN_FIELD_NUMBER: _ClassVar[int]
            GREATER_THAN_OR_EQUAL_FIELD_NUMBER: _ClassVar[int]
            GREATER_THAN_FIELD_NUMBER: _ClassVar[int]
            TOTAL_STEPS_FIELD_NUMBER: _ClassVar[int]
            start_at: Statement.Declaration
            increment: Expression
            multiplier: Expression
            less_than_or_equal: Expression
            less_than: Expression
            greater_than_or_equal: Expression
            greater_than: Expression
            total_steps: Expression
            def __init__(self, start_at: _Optional[_Union[Statement.Declaration, _Mapping]] = ..., increment: _Optional[_Union[Expression, _Mapping]] = ..., multiplier: _Optional[_Union[Expression, _Mapping]] = ..., less_than_or_equal: _Optional[_Union[Expression, _Mapping]] = ..., less_than: _Optional[_Union[Expression, _Mapping]] = ..., greater_than_or_equal: _Optional[_Union[Expression, _Mapping]] = ..., greater_than: _Optional[_Union[Expression, _Mapping]] = ..., total_steps: _Optional[_Union[Expression, _Mapping]] = ...) -> None: ...
        class RepeatedIteration(_message.Message):
            __slots__ = ("repeated_elements", "current_name")
            REPEATED_ELEMENTS_FIELD_NUMBER: _ClassVar[int]
            CURRENT_NAME_FIELD_NUMBER: _ClassVar[int]
            repeated_elements: Statement.Declaration
            current_name: str
            def __init__(self, repeated_elements: _Optional[_Union[Statement.Declaration, _Mapping]] = ..., current_name: _Optional[str] = ...) -> None: ...
        class MapIteration(_message.Message):
            __slots__ = ("map", "current_key_name", "current_value_name")
            MAP_FIELD_NUMBER: _ClassVar[int]
            CURRENT_KEY_NAME_FIELD_NUMBER: _ClassVar[int]
            CURRENT_VALUE_NAME_FIELD_NUMBER: _ClassVar[int]
            map: Statement.Declaration
            current_key_name: str
            current_value_name: str
            def __init__(self, map: _Optional[_Union[Statement.Declaration, _Mapping]] = ..., current_key_name: _Optional[str] = ..., current_value_name: _Optional[str] = ...) -> None: ...
        class BytesIteration(_message.Message):
            __slots__ = ("byte_sequence", "chunk_size", "total_chunks", "chunk_type", "current_name")
            BYTE_SEQUENCE_FIELD_NUMBER: _ClassVar[int]
            CHUNK_SIZE_FIELD_NUMBER: _ClassVar[int]
            TOTAL_CHUNKS_FIELD_NUMBER: _ClassVar[int]
            CHUNK_TYPE_FIELD_NUMBER: _ClassVar[int]
            CURRENT_NAME_FIELD_NUMBER: _ClassVar[int]
            byte_sequence: Statement.Declaration
            chunk_size: Expression
            total_chunks: Expression
            chunk_type: Type.BytesType
            current_name: str
            def __init__(self, byte_sequence: _Optional[_Union[Statement.Declaration, _Mapping]] = ..., chunk_size: _Optional[_Union[Expression, _Mapping]] = ..., total_chunks: _Optional[_Union[Expression, _Mapping]] = ..., chunk_type: _Optional[_Union[Type.BytesType, _Mapping]] = ..., current_name: _Optional[str] = ...) -> None: ...
        NUMERIC_SEQUENCE_ITERATION_FIELD_NUMBER: _ClassVar[int]
        REPEATED_ITERATION_FIELD_NUMBER: _ClassVar[int]
        MAP_ITERATION_FIELD_NUMBER: _ClassVar[int]
        BYTES_ITERATION_FIELD_NUMBER: _ClassVar[int]
        STATEMENTS_FIELD_NUMBER: _ClassVar[int]
        numeric_sequence_iteration: Statement.Iteration.NumericSequenceIteration
        repeated_iteration: Statement.Iteration.RepeatedIteration
        map_iteration: Statement.Iteration.MapIteration
        bytes_iteration: Statement.Iteration.BytesIteration
        statements: _containers.RepeatedCompositeFieldContainer[Statement]
        def __init__(self, numeric_sequence_iteration: _Optional[_Union[Statement.Iteration.NumericSequenceIteration, _Mapping]] = ..., repeated_iteration: _Optional[_Union[Statement.Iteration.RepeatedIteration, _Mapping]] = ..., map_iteration: _Optional[_Union[Statement.Iteration.MapIteration, _Mapping]] = ..., bytes_iteration: _Optional[_Union[Statement.Iteration.BytesIteration, _Mapping]] = ..., statements: _Optional[_Iterable[_Union[Statement, _Mapping]]] = ...) -> None: ...
    DECLARATION_FIELD_NUMBER: _ClassVar[int]
    STANDARD_OUTPUT_FIELD_NUMBER: _ClassVar[int]
    RETURN_FIELD_NUMBER: _ClassVar[int]
    CONDITIONAL_FIELD_NUMBER: _ClassVar[int]
    ITERATION_FIELD_NUMBER: _ClassVar[int]
    declaration: Statement.Declaration
    standard_output: Statement.StandardOutput
    conditional: Statement.Conditional
    iteration: Statement.Iteration
    def __init__(self, declaration: _Optional[_Union[Statement.Declaration, _Mapping]] = ..., standard_output: _Optional[_Union[Statement.StandardOutput, _Mapping]] = ..., conditional: _Optional[_Union[Statement.Conditional, _Mapping]] = ..., iteration: _Optional[_Union[Statement.Iteration, _Mapping]] = ..., **kwargs) -> None: ...

class Type(_message.Message):
    __slots__ = ("scalar_type", "enum_type", "bytes_type", "message_type", "repeated_type", "map_type")
    class ScalarType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        SCALAR_TYPE_UNDEFINED: _ClassVar[Type.ScalarType]
        TYPE_DOUBLE: _ClassVar[Type.ScalarType]
        TYPE_FLOAT: _ClassVar[Type.ScalarType]
        TYPE_INT64: _ClassVar[Type.ScalarType]
        TYPE_UINT64: _ClassVar[Type.ScalarType]
        TYPE_INT32: _ClassVar[Type.ScalarType]
        TYPE_FIXED64: _ClassVar[Type.ScalarType]
        TYPE_FIXED32: _ClassVar[Type.ScalarType]
        TYPE_BOOL: _ClassVar[Type.ScalarType]
        TYPE_STRING: _ClassVar[Type.ScalarType]
        TYPE_UINT32: _ClassVar[Type.ScalarType]
        TYPE_SFIXED32: _ClassVar[Type.ScalarType]
        TYPE_SFIXED64: _ClassVar[Type.ScalarType]
        TYPE_SINT32: _ClassVar[Type.ScalarType]
        TYPE_SINT64: _ClassVar[Type.ScalarType]
    SCALAR_TYPE_UNDEFINED: Type.ScalarType
    TYPE_DOUBLE: Type.ScalarType
    TYPE_FLOAT: Type.ScalarType
    TYPE_INT64: Type.ScalarType
    TYPE_UINT64: Type.ScalarType
    TYPE_INT32: Type.ScalarType
    TYPE_FIXED64: Type.ScalarType
    TYPE_FIXED32: Type.ScalarType
    TYPE_BOOL: Type.ScalarType
    TYPE_STRING: Type.ScalarType
    TYPE_UINT32: Type.ScalarType
    TYPE_SFIXED32: Type.ScalarType
    TYPE_SFIXED64: Type.ScalarType
    TYPE_SINT32: Type.ScalarType
    TYPE_SINT64: Type.ScalarType
    class EnumType(_message.Message):
        __slots__ = ("enum_full_name",)
        ENUM_FULL_NAME_FIELD_NUMBER: _ClassVar[int]
        enum_full_name: str
        def __init__(self, enum_full_name: _Optional[str] = ...) -> None: ...
    class BytesType(_message.Message):
        __slots__ = ("language_equivalent",)
        class LanguageEquivalent(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
            __slots__ = ()
            PROTOBUF_BYTES: _ClassVar[Type.BytesType.LanguageEquivalent]
            BASE64: _ClassVar[Type.BytesType.LanguageEquivalent]
            BYTE_ARRAY: _ClassVar[Type.BytesType.LanguageEquivalent]
            STREAM: _ClassVar[Type.BytesType.LanguageEquivalent]
        PROTOBUF_BYTES: Type.BytesType.LanguageEquivalent
        BASE64: Type.BytesType.LanguageEquivalent
        BYTE_ARRAY: Type.BytesType.LanguageEquivalent
        STREAM: Type.BytesType.LanguageEquivalent
        LANGUAGE_EQUIVALENT_FIELD_NUMBER: _ClassVar[int]
        language_equivalent: Type.BytesType.LanguageEquivalent
        def __init__(self, language_equivalent: _Optional[_Union[Type.BytesType.LanguageEquivalent, str]] = ...) -> None: ...
    class MessageType(_message.Message):
        __slots__ = ("message_full_name",)
        MESSAGE_FULL_NAME_FIELD_NUMBER: _ClassVar[int]
        message_full_name: str
        def __init__(self, message_full_name: _Optional[str] = ...) -> None: ...
    class RepeatedType(_message.Message):
        __slots__ = ("element_type", "language_equivalent")
        class LanguageEquivalent(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
            __slots__ = ()
            PROTOBUF_REPEATED: _ClassVar[Type.RepeatedType.LanguageEquivalent]
            ARRAY: _ClassVar[Type.RepeatedType.LanguageEquivalent]
            LIST: _ClassVar[Type.RepeatedType.LanguageEquivalent]
        PROTOBUF_REPEATED: Type.RepeatedType.LanguageEquivalent
        ARRAY: Type.RepeatedType.LanguageEquivalent
        LIST: Type.RepeatedType.LanguageEquivalent
        ELEMENT_TYPE_FIELD_NUMBER: _ClassVar[int]
        LANGUAGE_EQUIVALENT_FIELD_NUMBER: _ClassVar[int]
        element_type: Type
        language_equivalent: Type.RepeatedType.LanguageEquivalent
        def __init__(self, element_type: _Optional[_Union[Type, _Mapping]] = ..., language_equivalent: _Optional[_Union[Type.RepeatedType.LanguageEquivalent, str]] = ...) -> None: ...
    class MapType(_message.Message):
        __slots__ = ("key_type", "value_type", "language_equivalent")
        class LanguageEquivalent(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
            __slots__ = ()
            PROTOBUF_MAP: _ClassVar[Type.MapType.LanguageEquivalent]
            DICTIONARY: _ClassVar[Type.MapType.LanguageEquivalent]
        PROTOBUF_MAP: Type.MapType.LanguageEquivalent
        DICTIONARY: Type.MapType.LanguageEquivalent
        KEY_TYPE_FIELD_NUMBER: _ClassVar[int]
        VALUE_TYPE_FIELD_NUMBER: _ClassVar[int]
        LANGUAGE_EQUIVALENT_FIELD_NUMBER: _ClassVar[int]
        key_type: Type
        value_type: Type
        language_equivalent: Type.MapType.LanguageEquivalent
        def __init__(self, key_type: _Optional[_Union[Type, _Mapping]] = ..., value_type: _Optional[_Union[Type, _Mapping]] = ..., language_equivalent: _Optional[_Union[Type.MapType.LanguageEquivalent, str]] = ...) -> None: ...
    SCALAR_TYPE_FIELD_NUMBER: _ClassVar[int]
    ENUM_TYPE_FIELD_NUMBER: _ClassVar[int]
    BYTES_TYPE_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_TYPE_FIELD_NUMBER: _ClassVar[int]
    REPEATED_TYPE_FIELD_NUMBER: _ClassVar[int]
    MAP_TYPE_FIELD_NUMBER: _ClassVar[int]
    scalar_type: Type.ScalarType
    enum_type: Type.EnumType
    bytes_type: Type.BytesType
    message_type: Type.MessageType
    repeated_type: Type.RepeatedType
    map_type: Type.MapType
    def __init__(self, scalar_type: _Optional[_Union[Type.ScalarType, str]] = ..., enum_type: _Optional[_Union[Type.EnumType, _Mapping]] = ..., bytes_type: _Optional[_Union[Type.BytesType, _Mapping]] = ..., message_type: _Optional[_Union[Type.MessageType, _Mapping]] = ..., repeated_type: _Optional[_Union[Type.RepeatedType, _Mapping]] = ..., map_type: _Optional[_Union[Type.MapType, _Mapping]] = ...) -> None: ...

class Expression(_message.Message):
    __slots__ = ("null_value", "default_value", "name_value", "number_value", "boolean_value", "string_value", "enum_value", "bytes_value", "complex_value", "list_value", "map_value", "conditional_value", "description")
    class NullValue(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        NULL_VALUE: _ClassVar[Expression.NullValue]
    NULL_VALUE: Expression.NullValue
    class DefaultValue(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        DEFAULT_VALUE: _ClassVar[Expression.DefaultValue]
    DEFAULT_VALUE: Expression.DefaultValue
    class NameValue(_message.Message):
        __slots__ = ("name", "path")
        NAME_FIELD_NUMBER: _ClassVar[int]
        PATH_FIELD_NUMBER: _ClassVar[int]
        name: str
        path: _containers.RepeatedScalarFieldContainer[str]
        def __init__(self, name: _Optional[str] = ..., path: _Optional[_Iterable[str]] = ...) -> None: ...
    class BytesValue(_message.Message):
        __slots__ = ("base64_string", "file_stream")
        class FileStream(_message.Message):
            __slots__ = ("file_path",)
            FILE_PATH_FIELD_NUMBER: _ClassVar[int]
            file_path: Expression
            def __init__(self, file_path: _Optional[_Union[Expression, _Mapping]] = ...) -> None: ...
        BASE64_STRING_FIELD_NUMBER: _ClassVar[int]
        FILE_STREAM_FIELD_NUMBER: _ClassVar[int]
        base64_string: Expression
        file_stream: Expression.BytesValue.FileStream
        def __init__(self, base64_string: _Optional[_Union[Expression, _Mapping]] = ..., file_stream: _Optional[_Union[Expression.BytesValue.FileStream, _Mapping]] = ...) -> None: ...
    class ComplexValue(_message.Message):
        __slots__ = ("properties",)
        class PropertiesEntry(_message.Message):
            __slots__ = ("key", "value")
            KEY_FIELD_NUMBER: _ClassVar[int]
            VALUE_FIELD_NUMBER: _ClassVar[int]
            key: str
            value: Expression
            def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[Expression, _Mapping]] = ...) -> None: ...
        PROPERTIES_FIELD_NUMBER: _ClassVar[int]
        properties: _containers.MessageMap[str, Expression]
        def __init__(self, properties: _Optional[_Mapping[str, Expression]] = ...) -> None: ...
    class RepeatedValue(_message.Message):
        __slots__ = ("values",)
        VALUES_FIELD_NUMBER: _ClassVar[int]
        values: _containers.RepeatedCompositeFieldContainer[Expression]
        def __init__(self, values: _Optional[_Iterable[_Union[Expression, _Mapping]]] = ...) -> None: ...
    class MapValue(_message.Message):
        __slots__ = ("keys", "values")
        KEYS_FIELD_NUMBER: _ClassVar[int]
        VALUES_FIELD_NUMBER: _ClassVar[int]
        keys: _containers.RepeatedCompositeFieldContainer[Expression]
        values: _containers.RepeatedCompositeFieldContainer[Expression]
        def __init__(self, keys: _Optional[_Iterable[_Union[Expression, _Mapping]]] = ..., values: _Optional[_Iterable[_Union[Expression, _Mapping]]] = ...) -> None: ...
    class ConditionalOperator(_message.Message):
        __slots__ = ("condition", "on_true", "on_false")
        CONDITION_FIELD_NUMBER: _ClassVar[int]
        ON_TRUE_FIELD_NUMBER: _ClassVar[int]
        ON_FALSE_FIELD_NUMBER: _ClassVar[int]
        condition: Expression
        on_true: Expression
        on_false: Expression
        def __init__(self, condition: _Optional[_Union[Expression, _Mapping]] = ..., on_true: _Optional[_Union[Expression, _Mapping]] = ..., on_false: _Optional[_Union[Expression, _Mapping]] = ...) -> None: ...
    NULL_VALUE_FIELD_NUMBER: _ClassVar[int]
    DEFAULT_VALUE_FIELD_NUMBER: _ClassVar[int]
    NAME_VALUE_FIELD_NUMBER: _ClassVar[int]
    NUMBER_VALUE_FIELD_NUMBER: _ClassVar[int]
    BOOLEAN_VALUE_FIELD_NUMBER: _ClassVar[int]
    STRING_VALUE_FIELD_NUMBER: _ClassVar[int]
    ENUM_VALUE_FIELD_NUMBER: _ClassVar[int]
    BYTES_VALUE_FIELD_NUMBER: _ClassVar[int]
    COMPLEX_VALUE_FIELD_NUMBER: _ClassVar[int]
    LIST_VALUE_FIELD_NUMBER: _ClassVar[int]
    MAP_VALUE_FIELD_NUMBER: _ClassVar[int]
    CONDITIONAL_VALUE_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    null_value: Expression.NullValue
    default_value: Expression.DefaultValue
    name_value: Expression.NameValue
    number_value: float
    boolean_value: bool
    string_value: str
    enum_value: str
    bytes_value: Expression.BytesValue
    complex_value: Expression.ComplexValue
    list_value: Expression.RepeatedValue
    map_value: Expression.MapValue
    conditional_value: Expression.ConditionalOperator
    description: str
    def __init__(self, null_value: _Optional[_Union[Expression.NullValue, str]] = ..., default_value: _Optional[_Union[Expression.DefaultValue, str]] = ..., name_value: _Optional[_Union[Expression.NameValue, _Mapping]] = ..., number_value: _Optional[float] = ..., boolean_value: _Optional[bool] = ..., string_value: _Optional[str] = ..., enum_value: _Optional[str] = ..., bytes_value: _Optional[_Union[Expression.BytesValue, _Mapping]] = ..., complex_value: _Optional[_Union[Expression.ComplexValue, _Mapping]] = ..., list_value: _Optional[_Union[Expression.RepeatedValue, _Mapping]] = ..., map_value: _Optional[_Union[Expression.MapValue, _Mapping]] = ..., conditional_value: _Optional[_Union[Expression.ConditionalOperator, _Mapping]] = ..., description: _Optional[str] = ...) -> None: ...

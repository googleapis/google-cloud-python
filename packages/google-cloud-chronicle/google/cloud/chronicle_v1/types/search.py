# -*- coding: utf-8 -*-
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
#
from __future__ import annotations

from typing import MutableMapping, MutableSequence

import google.protobuf.any_pb2 as any_pb2  # type: ignore
import google.protobuf.timestamp_pb2 as timestamp_pb2  # type: ignore
import google.rpc.status_pb2 as status_pb2  # type: ignore
import google.type.date_pb2 as date_pb2  # type: ignore
import google.type.interval_pb2 as interval_pb2  # type: ignore
import proto  # type: ignore
from google.backstory.types import collection as gb_collection

from google.cloud.chronicle_v1.types import data_access_control, simulated_data
from google.cloud.chronicle_v1.types import entity as gcc_entity
from google.cloud.chronicle_v1.types import event as gcc_event

__protobuf__ = proto.module(
    package="google.cloud.chronicle.v1",
    manifest={
        "QueryDialect",
        "SearchSession",
        "SearchedResult",
        "SearchRequest",
        "ListSearchedResultsRequest",
        "ListSearchedResultsResponse",
        "SearchSessionMetadata",
        "SearchOperationMetadata",
        "DataTableExportMetadata",
        "TableMetadata",
        "ColumnSchema",
        "ColumnNames",
        "ResultRow",
        "StatsRecord",
        "StatsColumnData",
        "ColumnType",
        "SearchDataTableRowCell",
        "DataTableRecord",
        "EventRecord",
        "EntityContextRecord",
        "JoinRecord",
        "DetectionRecord",
    },
)


class QueryDialect(proto.Enum):
    r"""Specifies the dialect the Search Query is written in.

    Values:
        QUERY_DIALECT_UNSPECIFIED (0):
            Defaults to YL2.
        YL2 (1):
            YL2 query dialect.
        SQL (2):
            SQL query dialect.
    """

    QUERY_DIALECT_UNSPECIFIED = 0
    YL2 = 1
    SQL = 2


class SearchSession(proto.Message):
    r"""SearchSession represents an asynchronous search session.

    Attributes:
        name (str):
            Identifier. The resource name of the search session. Format:
            projects/{project}/locations/{location}/instances/{instance}/searchSessions/{search_session}
        query (str):
            Required. The search query, in the dialect set in
            ``dialect``. Example: 'ip=/172.*/ AND
            metadata.event_type!="NETWORK_CONNECTION" AND ( target.ip =
            "3.225.179.73" OR target.ip = "23.47.48.70")'
        time_range (google.type.interval_pb2.Interval):
            Required. Time range to search for [Inclusive start time,
            exclusive end time).
        dialect (google.cloud.chronicle_v1.types.QueryDialect):
            Optional. Specifies how to parse the 'query'
            string. If not specified, the query will be
            parsed as YL2.
        draft_data_access_scope (google.cloud.chronicle_v1.types.DataAccessScope):
            Optional. Data access scope used to filter
            events. This is intended to be used by admins to
            preview in-development scopes. Should only be
            called by users with global access.  If the
            caller does not have global access, the request
            will fail.
        metadata (google.cloud.chronicle_v1.types.SearchSessionMetadata):
            Output only. Metadata about the search
            session.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    query: str = proto.Field(
        proto.STRING,
        number=2,
    )
    time_range: interval_pb2.Interval = proto.Field(
        proto.MESSAGE,
        number=3,
        message=interval_pb2.Interval,
    )
    dialect: "QueryDialect" = proto.Field(
        proto.ENUM,
        number=4,
        enum="QueryDialect",
    )
    draft_data_access_scope: data_access_control.DataAccessScope = proto.Field(
        proto.MESSAGE,
        number=5,
        message=data_access_control.DataAccessScope,
    )
    metadata: "SearchSessionMetadata" = proto.Field(
        proto.MESSAGE,
        number=6,
        message="SearchSessionMetadata",
    )


class SearchedResult(proto.Message):
    r"""SearchedResult contains the results of a Search operation.

    Attributes:
        name (str):
            Identifier. The resource name of the search results. Format:
            projects/{project}/locations/{location}/instances/{instance}/searchSessions/{search_session}/searchedResults/{searched_result}
        result_row (google.cloud.chronicle_v1.types.ResultRow):
            Contains a flexible row which can support a
            standard UDM Event, Stats, Entity Context, Join
            result, Data Table, etc.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    result_row: "ResultRow" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="ResultRow",
    )


class SearchRequest(proto.Message):
    r"""Request message for the Search method.

    Attributes:
        parent (str):
            Required. The resource name of the instance
            on which to perform the search. Format:
            projects/{project}/locations/{location}/instances/{instance}
        query (str):
            Required. The search query, in the dialect set in
            ``dialect``. Example: 'ip=/172.*/ AND
            metadata.event_type!="NETWORK_CONNECTION" AND ( target.ip =
            "3.225.179.73" OR target.ip = "23.47.48.70")'
        time_range (google.type.interval_pb2.Interval):
            Required. Time range to search for [Inclusive start time,
            exclusive end time).
        dialect (google.cloud.chronicle_v1.types.QueryDialect):
            Optional. Specifies the dialect the Search
            Query is written in. If not specified, the query
            will be parsed as YL2.
        draft_data_access_scope (google.cloud.chronicle_v1.types.DataAccessScope):
            Optional. Data access scope used to filter
            events. This is intended to be used by admins to
            preview in-development scopes. Should only be
            called by users with global access.  If the
            caller does not have global access, the request
            will fail.
        result_limit (int):
            Optional. Requested maximum number of rows to materialize.
            The service may return fewer. If unspecified, a server-side
            default of 10,000 is used. The maximum value is 1,000,000.
            Some dialects have a lower maximum; see ``QueryDialect``.
        simulated_data_visibility (google.cloud.chronicle_v1.types.SimulatedDataVisibility):
            Optional. Specifies visibility of simulated
            data to include in search results.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    query: str = proto.Field(
        proto.STRING,
        number=2,
    )
    time_range: interval_pb2.Interval = proto.Field(
        proto.MESSAGE,
        number=3,
        message=interval_pb2.Interval,
    )
    dialect: "QueryDialect" = proto.Field(
        proto.ENUM,
        number=4,
        enum="QueryDialect",
    )
    draft_data_access_scope: data_access_control.DataAccessScope = proto.Field(
        proto.MESSAGE,
        number=5,
        message=data_access_control.DataAccessScope,
    )
    result_limit: int = proto.Field(
        proto.INT32,
        number=6,
    )
    simulated_data_visibility: simulated_data.SimulatedDataVisibility = proto.Field(
        proto.ENUM,
        number=7,
        enum=simulated_data.SimulatedDataVisibility,
    )


class ListSearchedResultsRequest(proto.Message):
    r"""Request message for the ListSearchedResults method.

    Attributes:
        parent (str):
            Required. The parent SearchSession resource name. Format:
            projects/{project}/locations/{location}/instances/{instance}/searchSessions/{search_session}
        page_size (int):
            Optional. The maximum number of results to
            return. The service may return fewer. If
            unspecified, at most 100 results will be
            returned. The maximum value is 1000.
        page_token (str):
            Optional. A page token, received from a previous
            ``ListSearchedResults`` call. Provide this to retrieve the
            subsequent page.
        order_by (str):
            Optional. The column to sort the results on. Example:
            "event_timestamp desc", "principal.hostname asc".
            Multi-columnar sorting is not supported.
        skip (int):
            Optional. The number of results to skip before starting to
            return results. This field should not be used in conjunction
            with page_token.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )
    order_by: str = proto.Field(
        proto.STRING,
        number=4,
    )
    skip: int = proto.Field(
        proto.INT32,
        number=5,
    )


class ListSearchedResultsResponse(proto.Message):
    r"""Response message for the ListSearchedResults method.

    Attributes:
        searched_results (MutableSequence[google.cloud.chronicle_v1.types.SearchedResult]):
            List of Searched Results.
        total_size (int):
            Total number of rows in the result set of the
            search query.
        column_names (google.cloud.chronicle_v1.types.ColumnNames):
            List of column names for the outcome section
            of the query result.
        column_schema (google.cloud.chronicle_v1.types.ColumnSchema):
            Column schema for the results based on the query columns.
            Contains metadata like data source, event_name etc.
        next_page_token (str):
            A token, which can be sent as ``page_token`` to retrieve the
            next page. If this field is omitted, there are no subsequent
            pages.
    """

    @property
    def raw_page(self):
        return self

    searched_results: MutableSequence["SearchedResult"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="SearchedResult",
    )
    total_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    column_names: "ColumnNames" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="ColumnNames",
    )
    column_schema: "ColumnSchema" = proto.Field(
        proto.MESSAGE,
        number=4,
        message="ColumnSchema",
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=5,
    )


class SearchSessionMetadata(proto.Message):
    r"""Metadata about the search session.

    Attributes:
        operation_id (str):
            Output only. The operation id corresponding
            to the search session which can be used to poll
            the operation resource to know its state and
            progress.
        start_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The start time of the session.
        end_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The end time of the session, if
            done.
        expire_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The time when the search results
            expire.
        result_row_count (int):
            Output only. Total number of rows returned in
            the search session.
        more_data_available (bool):
            Output only. If true, there are more search
            results available than what can be returned and
            have been omitted.
    """

    operation_id: str = proto.Field(
        proto.STRING,
        number=1,
    )
    start_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=2,
        message=timestamp_pb2.Timestamp,
    )
    end_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=3,
        message=timestamp_pb2.Timestamp,
    )
    expire_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=4,
        message=timestamp_pb2.Timestamp,
    )
    result_row_count: int = proto.Field(
        proto.INT32,
        number=5,
    )
    more_data_available: bool = proto.Field(
        proto.BOOL,
        number=6,
    )


class SearchOperationMetadata(proto.Message):
    r"""Metadata for the google.longrunning.Operation returned by the
    Search method.

    Attributes:
        state (google.cloud.chronicle_v1.types.SearchOperationMetadata.State):
            Output only. State of the Search operation.
        start_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The start time of the search.
        end_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The end time of the search, if
            done.
        expire_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The time when the search results
            expire.
        progress (int):
            Output only. Progress Percentage of the
            search LRO, ranges from 0 to 100.
        datatable_export_metadata (google.cloud.chronicle_v1.types.DataTableExportMetadata):
            Output only. Metadata of the data table
            export operation if the search results are
            written to a Data Table.
    """

    class State(proto.Enum):
        r"""State of the Search operation.

        Values:
            STATE_UNSPECIFIED (0):
                Unspecified state.
            RUNNING (1):
                Initial state, Search operation is running.
            SUCCEEDED (2):
                Search operation completed, results are
                available.
            FAILED (3):
                Search operation failed.
            CANCELLED (4):
                Search operation was cancelled.
            EXPIRED (5):
                Search operation expired.
        """

        STATE_UNSPECIFIED = 0
        RUNNING = 1
        SUCCEEDED = 2
        FAILED = 3
        CANCELLED = 4
        EXPIRED = 5

    state: State = proto.Field(
        proto.ENUM,
        number=1,
        enum=State,
    )
    start_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=2,
        message=timestamp_pb2.Timestamp,
    )
    end_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=3,
        message=timestamp_pb2.Timestamp,
    )
    expire_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=4,
        message=timestamp_pb2.Timestamp,
    )
    progress: int = proto.Field(
        proto.INT32,
        number=5,
    )
    datatable_export_metadata: "DataTableExportMetadata" = proto.Field(
        proto.MESSAGE,
        number=6,
        message="DataTableExportMetadata",
    )


class DataTableExportMetadata(proto.Message):
    r"""Metadata about a DataTable export operation.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        error (google.rpc.status_pb2.Status):
            The error result of the export operation in
            case of failure.

            This field is a member of `oneof`_ ``result_metadata_or_error``.
        result_metadata (google.cloud.chronicle_v1.types.DataTableExportMetadata.ResultMetadata):
            Metadata about the export operation's result
            in case of success.

            This field is a member of `oneof`_ ``result_metadata_or_error``.
        data_table (str):
            The name of the DataTable.
    """

    class ResultMetadata(proto.Message):
        r"""The result of the export operation.

        Attributes:
            datatable_export_operation_id (str):
                The operation ID of the export operation.
            rows_count (int):
                The number of rows exported to the datatable.
        """

        datatable_export_operation_id: str = proto.Field(
            proto.STRING,
            number=1,
        )
        rows_count: int = proto.Field(
            proto.INT32,
            number=2,
        )

    error: status_pb2.Status = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="result_metadata_or_error",
        message=status_pb2.Status,
    )
    result_metadata: ResultMetadata = proto.Field(
        proto.MESSAGE,
        number=3,
        oneof="result_metadata_or_error",
        message=ResultMetadata,
    )
    data_table: str = proto.Field(
        proto.STRING,
        number=1,
    )


class TableMetadata(proto.Message):
    r"""Metadata about a table used in a query.

    Attributes:
        table (str):
            The alias of the table in the query.
        data_source (google.cloud.chronicle_v1.types.TableMetadata.DataSource):
            The type of data source.
        index (int):
            The index of the table in the query.
    """

    class DataSource(proto.Enum):
        r"""The type of data source.

        Values:
            DATA_SOURCE_UNSPECIFIED (0):
                Unspecified data source.
            EVENTS (1):
                UDM events.
            ENTITY_CONTEXT (2):
                Entity context.
            DATA_TABLES (3):
                Data tables.
            DETECTIONS (4):
                Detections.
            SOAR_CASE (5):
                SOAR cases.
            SOAR_CASE_HISTORY (6):
                SOAR case histories.
        """

        DATA_SOURCE_UNSPECIFIED = 0
        EVENTS = 1
        ENTITY_CONTEXT = 2
        DATA_TABLES = 3
        DETECTIONS = 4
        SOAR_CASE = 5
        SOAR_CASE_HISTORY = 6

    table: str = proto.Field(
        proto.STRING,
        number=1,
    )
    data_source: DataSource = proto.Field(
        proto.ENUM,
        number=2,
        enum=DataSource,
    )
    index: int = proto.Field(
        proto.INT32,
        number=3,
    )


class ColumnSchema(proto.Message):
    r"""Schema of the tables used in a query.

    Attributes:
        metadata (MutableSequence[google.cloud.chronicle_v1.types.TableMetadata]):
            Metadata about the tables used in the query.
    """

    metadata: MutableSequence["TableMetadata"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="TableMetadata",
    )


class ColumnNames(proto.Message):
    r"""List of column names for the outcome section of the query
    result.

    Attributes:
        names (MutableSequence[str]):
            List of column names.
    """

    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=1,
    )


class ResultRow(proto.Message):
    r"""ResultRow is a flexible collection that captures a search
    result row. It can currently support UDM Events, Entity
    Contexts, Data Tables, Join results, etc. and will support all
    other data sources in the future.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        event_record (google.cloud.chronicle_v1.types.EventRecord):
            UDM event.

            This field is a member of `oneof`_ ``result``.
        stats_record (google.cloud.chronicle_v1.types.StatsRecord):
            Stats record.

            This field is a member of `oneof`_ ``result``.
        entity_context_record (google.cloud.chronicle_v1.types.EntityContextRecord):
            Entity context graph.

            This field is a member of `oneof`_ ``result``.
        join_record (google.cloud.chronicle_v1.types.JoinRecord):
            Join results.

            This field is a member of `oneof`_ ``result``.
        detection_record (google.cloud.chronicle_v1.types.DetectionRecord):
            Detection.

            This field is a member of `oneof`_ ``result``.
        data_table_record (google.cloud.chronicle_v1.types.DataTableRecord):
            Data table.

            This field is a member of `oneof`_ ``result``.
        outcomes (MutableSequence[google.cloud.chronicle_v1.types.ColumnType]):
            Outcome fields for an event specified in
            query request.
    """

    event_record: "EventRecord" = proto.Field(
        proto.MESSAGE,
        number=1,
        oneof="result",
        message="EventRecord",
    )
    stats_record: "StatsRecord" = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="result",
        message="StatsRecord",
    )
    entity_context_record: "EntityContextRecord" = proto.Field(
        proto.MESSAGE,
        number=3,
        oneof="result",
        message="EntityContextRecord",
    )
    join_record: "JoinRecord" = proto.Field(
        proto.MESSAGE,
        number=4,
        oneof="result",
        message="JoinRecord",
    )
    detection_record: "DetectionRecord" = proto.Field(
        proto.MESSAGE,
        number=5,
        oneof="result",
        message="DetectionRecord",
    )
    data_table_record: "DataTableRecord" = proto.Field(
        proto.MESSAGE,
        number=6,
        oneof="result",
        message="DataTableRecord",
    )
    outcomes: MutableSequence["ColumnType"] = proto.RepeatedField(
        proto.MESSAGE,
        number=7,
        message="ColumnType",
    )


class StatsRecord(proto.Message):
    r"""StatsRecord contains a row in the response of a stats query.

    Attributes:
        results (MutableSequence[google.cloud.chronicle_v1.types.StatsColumnData]):
            Contains all columns resulting from a stats
            query and one row of values.
    """

    results: MutableSequence["StatsColumnData"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="StatsColumnData",
    )


class StatsColumnData(proto.Message):
    r"""Represents a single column with a single cell in the set of
    columns returned as the stats query result.

    Attributes:
        column (str):
            Used to store column names.
        values (google.cloud.chronicle_v1.types.ColumnType):
            Store the values in a single column.
    """

    column: str = proto.Field(
        proto.STRING,
        number=1,
    )
    values: "ColumnType" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="ColumnType",
    )


class ColumnType(proto.Message):
    r"""Singular vs list of values in a single column.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        value (google.cloud.chronicle_v1.types.ColumnType.ColumnValue):
            Single value in a column.

            This field is a member of `oneof`_ ``type``.
        list_ (google.cloud.chronicle_v1.types.ColumnType.ColumnValueList):
            List of values in a column e.g. IPs.

            This field is a member of `oneof`_ ``type``.
    """

    class ColumnValue(proto.Message):
        r"""Represents a single value in the set of values returned as
        the query result.

        This message has `oneof`_ fields (mutually exclusive fields).
        For each oneof, at most one member field can be set at the same time.
        Setting any member of the oneof automatically clears all other
        members.

        .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

        Attributes:
            null_val (bool):
                True if the value is NULL.

                This field is a member of `oneof`_ ``value``.
            bool_val (bool):
                Boolean value.

                This field is a member of `oneof`_ ``value``.
            bytes_val (bytes):
                Bytes value.

                This field is a member of `oneof`_ ``value``.
            double_val (float):
                Double value.

                This field is a member of `oneof`_ ``value``.
            int64_val (int):
                Integer value (signed).

                This field is a member of `oneof`_ ``value``.
            uint64_val (int):
                Un-signed integer value.

                This field is a member of `oneof`_ ``value``.
            string_val (str):
                String value. Enum values are returned as
                strings.

                This field is a member of `oneof`_ ``value``.
            timestamp_val (google.protobuf.timestamp_pb2.Timestamp):
                Timestamp values.

                This field is a member of `oneof`_ ``value``.
            date_val (google.type.date_pb2.Date):
                Date values.

                This field is a member of `oneof`_ ``value``.
            proto_val (google.protobuf.any_pb2.Any):
                For any proto values that are not any of the
                above.

                This field is a member of `oneof`_ ``value``.
        """

        null_val: bool = proto.Field(
            proto.BOOL,
            number=1,
            oneof="value",
        )
        bool_val: bool = proto.Field(
            proto.BOOL,
            number=2,
            oneof="value",
        )
        bytes_val: bytes = proto.Field(
            proto.BYTES,
            number=3,
            oneof="value",
        )
        double_val: float = proto.Field(
            proto.DOUBLE,
            number=4,
            oneof="value",
        )
        int64_val: int = proto.Field(
            proto.INT64,
            number=5,
            oneof="value",
        )
        uint64_val: int = proto.Field(
            proto.UINT64,
            number=6,
            oneof="value",
        )
        string_val: str = proto.Field(
            proto.STRING,
            number=7,
            oneof="value",
        )
        timestamp_val: timestamp_pb2.Timestamp = proto.Field(
            proto.MESSAGE,
            number=8,
            oneof="value",
            message=timestamp_pb2.Timestamp,
        )
        date_val: date_pb2.Date = proto.Field(
            proto.MESSAGE,
            number=9,
            oneof="value",
            message=date_pb2.Date,
        )
        proto_val: any_pb2.Any = proto.Field(
            proto.MESSAGE,
            number=10,
            oneof="value",
            message=any_pb2.Any,
        )

    class ColumnValueList(proto.Message):
        r"""Store list of values for a single column.

        Attributes:
            values (MutableSequence[google.cloud.chronicle_v1.types.ColumnType.ColumnValue]):
                List of values in one cell of the column.
        """

        values: MutableSequence["ColumnType.ColumnValue"] = proto.RepeatedField(
            proto.MESSAGE,
            number=1,
            message="ColumnType.ColumnValue",
        )

    value: ColumnValue = proto.Field(
        proto.MESSAGE,
        number=1,
        oneof="type",
        message=ColumnValue,
    )
    list_: ColumnValueList = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="type",
        message=ColumnValueList,
    )


class SearchDataTableRowCell(proto.Message):
    r"""Contains a key-value pair of column name and its value. It
    represents a cell in the Data Table.

    Attributes:
        column (str):
            The name of the column.
        value (str):
            The value of the column.
    """

    column: str = proto.Field(
        proto.STRING,
        number=1,
    )
    value: str = proto.Field(
        proto.STRING,
        number=2,
    )


class DataTableRecord(proto.Message):
    r"""DataTableRecord contains information about a Data table.

    Attributes:
        data_table (str):
            The resource name of the Data table. Format:
            projects/{project_id}/locations/{location}/instances/{instances}/dataTables/{data_table}
        cells (MutableSequence[google.cloud.chronicle_v1.types.SearchDataTableRowCell]):
            Stores information about a single row of a
            Data table.
    """

    data_table: str = proto.Field(
        proto.STRING,
        number=1,
    )
    cells: MutableSequence["SearchDataTableRowCell"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="SearchDataTableRowCell",
    )


class EventRecord(proto.Message):
    r"""EventRecord stores information about a UDM event.

    Attributes:
        event (google.cloud.chronicle_v1.types.Event):
            The UDM Event.
        event_log_token (bytes):
            Raw log tokens mapped to the event. Can be
            used to locate the raw log entry that generated
            the event.
        alert_number (int):
            If the event should be treated as an alert,
            the unique identifier for the alert.
        alert_view_id (bytes):
            Alert View specific Id. Helps create a link
            to Alert View.
        annotations (MutableSequence[google.cloud.chronicle_v1.types.EventRecord.Annotation]):
            Annotations added to an event.
        detections (MutableSequence[google.backstory.types.Collection]):
            Detections associated with an event.
        table (str):
            User defined table name for the event in
            joins query.
    """

    class Annotation(proto.Enum):
        r"""Annotation for an event.

        Values:
            ANNOTATION_UNSPECIFIED (0):
                Unspecified - no annotation to display.
            ANNOTATION_ALERT (1):
                Event is associated with one or more alerts.
        """

        ANNOTATION_UNSPECIFIED = 0
        ANNOTATION_ALERT = 1

    event: gcc_event.Event = proto.Field(
        proto.MESSAGE,
        number=1,
        message=gcc_event.Event,
    )
    event_log_token: bytes = proto.Field(
        proto.BYTES,
        number=2,
    )
    alert_number: int = proto.Field(
        proto.INT32,
        number=3,
    )
    alert_view_id: bytes = proto.Field(
        proto.BYTES,
        number=4,
    )
    annotations: MutableSequence[Annotation] = proto.RepeatedField(
        proto.ENUM,
        number=5,
        enum=Annotation,
    )
    detections: MutableSequence[gb_collection.Collection] = proto.RepeatedField(
        proto.MESSAGE,
        number=6,
        message=gb_collection.Collection,
    )
    table: str = proto.Field(
        proto.STRING,
        number=7,
    )


class EntityContextRecord(proto.Message):
    r"""EntityContextRecord stores information about a entity context
    graph.

    Attributes:
        entity (google.cloud.chronicle_v1.types.Entity):
            The entity information to be retrieved with
            UDM ECG search.
        event_log_token (str):
            Raw log tokens mapped to the event that
            created the entity. This is only for entity
            context events.
        timed (bool):
            If the entity is timed or not.
        table (str):
            User defined table name for the entity in
            joins query.
    """

    entity: gcc_entity.Entity = proto.Field(
        proto.MESSAGE,
        number=1,
        message=gcc_entity.Entity,
    )
    event_log_token: str = proto.Field(
        proto.STRING,
        number=2,
    )
    timed: bool = proto.Field(
        proto.BOOL,
        number=3,
    )
    table: str = proto.Field(
        proto.STRING,
        number=4,
    )


class JoinRecord(proto.Message):
    r"""JoinRecord stores information about a join result.

    Attributes:
        events (MutableSequence[google.cloud.chronicle_v1.types.EventRecord]):
            The events that are joined.
        entities (MutableSequence[google.cloud.chronicle_v1.types.EntityContextRecord]):
            The entities that are joined.
        data_tables (MutableSequence[google.cloud.chronicle_v1.types.DataTableRecord]):
            The data tables that are joined.
    """

    events: MutableSequence["EventRecord"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="EventRecord",
    )
    entities: MutableSequence["EntityContextRecord"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="EntityContextRecord",
    )
    data_tables: MutableSequence["DataTableRecord"] = proto.RepeatedField(
        proto.MESSAGE,
        number=3,
        message="DataTableRecord",
    )


class DetectionRecord(proto.Message):
    r"""DetectionRecord stores information about a detection.

    Attributes:
        id (bytes):
            The ID of the detection.
        collection (google.backstory.types.Collection):
            The detection.
    """

    id: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    collection: gb_collection.Collection = proto.Field(
        proto.MESSAGE,
        number=2,
        message=gb_collection.Collection,
    )


__all__ = tuple(sorted(__protobuf__.manifest))

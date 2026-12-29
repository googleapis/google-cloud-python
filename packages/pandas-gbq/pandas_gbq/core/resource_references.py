# Copyright (c) 2026 pandas-gbq Authors All rights reserved.
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file.

from __future__ import annotations

import dataclasses
import re
import unicodedata
from typing import Union

_TABLE_REFEREENCE_PATTERN = re.compile(
    # In the past, organizations could prefix their project IDs with a domain
    # name. Such projects still exist, especially at Google.
    r"^(?P<legacy_project_domain>[^:]+:)?"
    r"(?P<project>[^.]+)\."
    # Match dataset or catalog + namespace.
    #
    # Namespace could be arbitrarily deeply nested in Iceberg/BigLake. Support
    # this without catastrophic backtracking by moving the trailing "." to the
    # table group.
    r"(?P<inner_parts>.*)"
    # Table names can't contain ".", as that's used as the separator.
    r"\.(?P<table>[^.]+)\Z"
)

_INVALID_TABLE_ID_CHARS_PATTERN = re.compile(r"[`\\/?#\s\x00-\x1f\x7f]")


@dataclasses.dataclass(frozen=True)
class BigLakeTableId:
    project: str
    catalog: str
    namespace: tuple[str, ...]
    table: str


@dataclasses.dataclass(frozen=True)
class BigQueryTableId:
    project_id: str
    dataset_id: str
    table_id: str


def parse_table_id(table_id: str) -> Union[BigLakeTableId, BigQueryTableId]:
    """Turn a string into a BigLakeTableId or BigQueryTableId.

    Raises:
        ValueError: If the table ID is invalid.
    """
    regex_match = _TABLE_REFEREENCE_PATTERN.match(table_id)
    if not regex_match:
        raise ValueError(f"Invalid table ID: {table_id}")

    inner_parts = regex_match.group("inner_parts").split(".")
    if any(part == "" for part in inner_parts):
        raise ValueError(f"Invalid table ID: {table_id}")

    # The parsed parts are interpolated into backtick-quoted table references in
    # generated SQL (see core/biglake.py and core/sample.py) and REST URL paths
    # (google-cloud-bigquery TableReference.path). Reject backticks, backslashes,
    # URL delimiters (/, ?, #), whitespace, and ASCII control characters.
    # BigQuery permits Unicode space separators in the table name only.
    for match in _INVALID_TABLE_ID_CHARS_PATTERN.finditer(table_id):
        if (
            len(inner_parts) == 1
            and match.start() >= regex_match.start("table")
            and unicodedata.category(match.group()) == "Zs"
        ):
            continue
        raise ValueError(f"Invalid table ID: {table_id}")

    legacy_project_domain = regex_match.group("legacy_project_domain") or ""
    project = f"{legacy_project_domain}{regex_match.group('project')}"

    if len(inner_parts) == 1:
        return BigQueryTableId(
            project_id=project,
            dataset_id=inner_parts[0],
            table_id=regex_match.group("table"),
        )

    return BigLakeTableId(
        project=project,
        catalog=inner_parts[0],
        namespace=tuple(inner_parts[1:]),
        table=regex_match.group("table"),
    )

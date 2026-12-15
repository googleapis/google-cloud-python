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

import google.protobuf.field_mask_pb2 as field_mask_pb2  # type: ignore
import proto  # type: ignore

from google.ads.admanager_v1.types import ad_product_messages

__protobuf__ = proto.module(
    package="google.ads.admanager.v1",
    manifest={
        "GetAdProductRequest",
        "ListAdProductsRequest",
        "ListAdProductsResponse",
        "CreateAdProductRequest",
        "BatchCreateAdProductsRequest",
        "BatchCreateAdProductsResponse",
        "UpdateAdProductRequest",
        "BatchUpdateAdProductsRequest",
        "BatchUpdateAdProductsResponse",
        "BatchArchiveAdProductsRequest",
        "BatchArchiveAdProductsResponse",
        "BatchUnarchiveAdProductsRequest",
        "BatchUnarchiveAdProductsResponse",
    },
)


class GetAdProductRequest(proto.Message):
    r"""Request object for ``GetAdProduct`` method.

    Attributes:
        name (str):
            Required. The resource name of the AdProduct. Format:
            ``networks/{network_code}/adProducts/{ad_product_id}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListAdProductsRequest(proto.Message):
    r"""Request object for ``ListAdProducts`` method.

    Attributes:
        parent (str):
            Required. The parent, which owns this collection of
            AdProducts. Format: ``networks/{network_code}``
        page_size (int):
            Optional. The maximum number of ``AdProducts`` to return.
            The service may return fewer than this value. If
            unspecified, at most 50 ``AdProducts`` will be returned. The
            maximum value is 1000; values greater than 1000 will be
            coerced to 1000.
        page_token (str):
            Optional. A page token, received from a previous
            ``ListAdProducts`` call. Provide this to retrieve the
            subsequent page.

            When paginating, all other parameters provided to
            ``ListAdProducts`` must match the call that provided the
            page token.
        filter (str):
            Optional. Expression to filter the response. See syntax
            details at
            https://developers.google.com/ad-manager/api/beta/filters

            Syntax summary: double-quoted ``"..."`` (never ``'...'``)
            strings and RFC 3339 timestamps, full resource names on
            reference fields (for example,
            ``order = "networks/123/orders/456"``, not ``*Id`` or bare
            IDs), prefix or suffix ``*`` wildcards with ``=``
            (``displayName = "foo*"``), ``:`` for substring or
            repeated-field matching, unquoted enums and booleans,
            uppercase ``AND``/``OR``/``NOT``, and standalone
            ``IN(field, SET(v1, v2))`` (not ``field IN (...)``).

            **Filterable fields:**

            - ``dateTimeRange.endTime``
            - ``dateTimeRange.startTime``
            - ``description``
            - ``displayName``
            - ``inventoryType``
            - ``name``
            - ``status``
            - ``verticalAdCategories``
        order_by (str):
            Optional. Expression to specify sorting
            order. See syntax details at
            https://developers.google.com/ad-manager/api/beta/filters#order
        skip (int):
            Optional. Number of individual resources to
            skip while paginating.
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
    filter: str = proto.Field(
        proto.STRING,
        number=4,
    )
    order_by: str = proto.Field(
        proto.STRING,
        number=5,
    )
    skip: int = proto.Field(
        proto.INT32,
        number=6,
    )


class ListAdProductsResponse(proto.Message):
    r"""Response object for ``ListAdProductsRequest`` containing matching
    ``AdProduct`` objects.

    Attributes:
        ad_products (MutableSequence[google.ads.admanager_v1.types.AdProduct]):
            The ``AdProduct`` objects from the specified network.
        next_page_token (str):
            A token, which can be sent as ``page_token`` to retrieve the
            next page. If this field is omitted, there are no subsequent
            pages.
        total_size (int):
            Total number of ``AdProduct`` objects. If a filter was
            included in the request, this reflects the total number
            after the filtering is applied.

            ``total_size`` won't be calculated in the response unless it
            has been included in a response field mask. The response
            field mask can be provided to the method by using the URL
            parameter ``$fields`` or ``fields``, or by using the
            HTTP/gRPC header ``X-Goog-FieldMask``.

            For more information, see
            https://developers.google.com/ad-manager/api/beta/field-masks
    """

    @property
    def raw_page(self):
        return self

    ad_products: MutableSequence[ad_product_messages.AdProduct] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=ad_product_messages.AdProduct,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )
    total_size: int = proto.Field(
        proto.INT32,
        number=3,
    )


class CreateAdProductRequest(proto.Message):
    r"""Request object for ``CreateAdProduct`` method.

    Attributes:
        parent (str):
            Required. The parent resource where this ``AdProduct`` will
            be created. Format: ``networks/{network_code}``
        ad_product (google.ads.admanager_v1.types.AdProduct):
            Required. The ``AdProduct`` to create.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    ad_product: ad_product_messages.AdProduct = proto.Field(
        proto.MESSAGE,
        number=2,
        message=ad_product_messages.AdProduct,
    )


class BatchCreateAdProductsRequest(proto.Message):
    r"""Request object for ``BatchCreateAdProducts`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``AdProducts`` will be
            created. Format: ``networks/{network_code}`` The parent
            field in the CreateAdProductRequest must match this field.
        requests (MutableSequence[google.ads.admanager_v1.types.CreateAdProductRequest]):
            Required. The ``AdProduct`` objects to create. A maximum of
            100 objects can be created in a batch.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    requests: MutableSequence["CreateAdProductRequest"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="CreateAdProductRequest",
    )


class BatchCreateAdProductsResponse(proto.Message):
    r"""Response object for ``BatchCreateAdProducts`` method.

    Attributes:
        ad_products (MutableSequence[google.ads.admanager_v1.types.AdProduct]):
            The ``AdProduct`` objects created.
    """

    ad_products: MutableSequence[ad_product_messages.AdProduct] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=ad_product_messages.AdProduct,
    )


class UpdateAdProductRequest(proto.Message):
    r"""Request object for ``UpdateAdProduct`` method.

    Attributes:
        ad_product (google.ads.admanager_v1.types.AdProduct):
            Required. The ``AdProduct`` to update.

            The ``AdProduct``'s ``name`` is used to identify the
            ``AdProduct`` to update.
        update_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. The list of fields to update.
    """

    ad_product: ad_product_messages.AdProduct = proto.Field(
        proto.MESSAGE,
        number=1,
        message=ad_product_messages.AdProduct,
    )
    update_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=2,
        message=field_mask_pb2.FieldMask,
    )


class BatchUpdateAdProductsRequest(proto.Message):
    r"""Request object for ``BatchUpdateAdProducts`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``AdProducts`` will be
            updated. Format: ``networks/{network_code}``
        requests (MutableSequence[google.ads.admanager_v1.types.UpdateAdProductRequest]):
            Required. The ``AdProduct`` objects to update. A maximum of
            100 objects can be updated in a batch.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    requests: MutableSequence["UpdateAdProductRequest"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="UpdateAdProductRequest",
    )


class BatchUpdateAdProductsResponse(proto.Message):
    r"""Response object for ``BatchUpdateAdProducts`` method.

    Attributes:
        ad_products (MutableSequence[google.ads.admanager_v1.types.AdProduct]):
            The ``AdProduct`` objects updated.
    """

    ad_products: MutableSequence[ad_product_messages.AdProduct] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=ad_product_messages.AdProduct,
    )


class BatchArchiveAdProductsRequest(proto.Message):
    r"""Request object for ``BatchArchiveAdProducts`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``AdProducts`` will be
            archived. Format: ``networks/{network_code}``
        names (MutableSequence[str]):
            Required. The names of the ``AdProduct`` objects to archive.
            A maximum of 100 objects can be archived in a batch.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


class BatchArchiveAdProductsResponse(proto.Message):
    r"""Response object for ``BatchArchiveAdProducts`` method."""


class BatchUnarchiveAdProductsRequest(proto.Message):
    r"""Request object for ``BatchUnarchiveAdProducts`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``AdProducts`` will be
            unarchived. Format: ``networks/{network_code}``
        names (MutableSequence[str]):
            Required. The names of the ``AdProduct`` objects to
            unarchive. A maximum of 100 objects can be unarchived in a
            batch.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


class BatchUnarchiveAdProductsResponse(proto.Message):
    r"""Response object for ``BatchUnarchiveAdProducts`` method."""


__all__ = tuple(sorted(__protobuf__.manifest))

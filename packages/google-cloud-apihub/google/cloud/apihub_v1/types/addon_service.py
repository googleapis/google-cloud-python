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

import google.protobuf.timestamp_pb2 as timestamp_pb2  # type: ignore
import proto  # type: ignore

from google.cloud.apihub_v1.types import common_fields

__protobuf__ = proto.module(
    package="google.cloud.apihub.v1",
    manifest={
        "Addon",
        "EnvironmentFilter",
        "GatewayPluginConfig",
        "ApigeeXHybridConfig",
        "ApigeeEdgeConfig",
        "ApigeeOPDKConfig",
        "GatewayPluginAddonConfig",
        "AllDataAddonConfig",
        "AddonConfig",
        "GetAddonRequest",
        "ManageAddonConfigRequest",
        "ListAddonsRequest",
        "ListAddonsResponse",
    },
)


class Addon(proto.Message):
    r"""Addon resource.

    Attributes:
        name (str):
            Identifier. The name of the addon to enable. Format:
            ``projects/{project}/locations/{location}/addons/{addon}``.
        display_name (str):
            Required. The display name of the addon.
        description (str):
            Optional. The description of the addon.
        data_source (google.cloud.apihub_v1.types.DataSource):
            Required. The data source on which the addon operates. This
            determines which field in the ``config`` oneof is used.
        create_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The time at which the addon was
            created.
        update_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The time at which the addon was
            last updated.
        config (google.cloud.apihub_v1.types.AddonConfig):
            Required. The configuration of the addon.
        state (google.cloud.apihub_v1.types.AddonState):
            Output only. The state of the addon.
        boost_spec_gemini_region_id (str):
            Output only. The Vertex AI region where the BoostSpec Gemini
            model calls run for this API Hub instance. Populated only
            for the SpecGen addon (``system-spec-generation``); other
            addons leave this field empty.

            ``gemini-2.5-flash`` is not available in every API Hub
            region, so the effective region may differ from the API Hub
            instance's own region. The value follows these semantics:

            - ``""``: BoostSpec is disabled in this region (the addon is
              not SpecGen, or the API Hub instance region has no
              configured Gemini endpoint or fallback).
            - Equal to the API Hub instance region: BoostSpec calls run
              in-region.
            - Differs from the API Hub instance region: BoostSpec calls
              run in the specified fallback region.

            Callers rendering this field can derive the three display
            states from this single field combined with the API Hub
            instance region.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=2,
    )
    description: str = proto.Field(
        proto.STRING,
        number=3,
    )
    data_source: common_fields.DataSource = proto.Field(
        proto.ENUM,
        number=4,
        enum=common_fields.DataSource,
    )
    create_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=5,
        message=timestamp_pb2.Timestamp,
    )
    update_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=6,
        message=timestamp_pb2.Timestamp,
    )
    config: "AddonConfig" = proto.Field(
        proto.MESSAGE,
        number=7,
        message="AddonConfig",
    )
    state: common_fields.AddonState = proto.Field(
        proto.ENUM,
        number=8,
        enum=common_fields.AddonState,
    )
    boost_spec_gemini_region_id: str = proto.Field(
        proto.STRING,
        number=9,
    )


class EnvironmentFilter(proto.Message):
    r"""Filter for environments.

    Attributes:
        all_environments (bool):
            Optional. Indicates if this filter should
            match all environments or only a subset of
            environments. If set to true, all environments
            are matched.
        environments (MutableSequence[str]):
            Optional. If provided, only environments in this list are
            matched. This field is ignored if ``all_environments`` is
            true.
    """

    all_environments: bool = proto.Field(
        proto.BOOL,
        number=2,
    )
    environments: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=3,
    )


class GatewayPluginConfig(proto.Message):
    r"""Configuration for a gateway plugin.
    This is used to specify configs for different gateways.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        apigee_x_hybrid_config (google.cloud.apihub_v1.types.ApigeeXHybridConfig):
            Configuration for Apigee X and Apigee Hybrid
            gateways.

            This field is a member of `oneof`_ ``config``.
        apigee_edge_config (google.cloud.apihub_v1.types.ApigeeEdgeConfig):
            Configuration for Apigee Edge gateways.

            This field is a member of `oneof`_ ``config``.
        apigee_opdk_config (google.cloud.apihub_v1.types.ApigeeOPDKConfig):
            Configuration for Apigee OPDK gateways.

            This field is a member of `oneof`_ ``config``.
        plugin_instance (str):
            Required. The name of the gateway plugin
            instance for which the config is to be
            specified. Format:

            projects/{project}/locations/{location}/plugins/{plugin}/instances/{instance}
    """

    apigee_x_hybrid_config: "ApigeeXHybridConfig" = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="config",
        message="ApigeeXHybridConfig",
    )
    apigee_edge_config: "ApigeeEdgeConfig" = proto.Field(
        proto.MESSAGE,
        number=3,
        oneof="config",
        message="ApigeeEdgeConfig",
    )
    apigee_opdk_config: "ApigeeOPDKConfig" = proto.Field(
        proto.MESSAGE,
        number=4,
        oneof="config",
        message="ApigeeOPDKConfig",
    )
    plugin_instance: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ApigeeXHybridConfig(proto.Message):
    r"""Configuration for Apigee X and Apigee Hybrid gateways.
    Applicability of a filter is determined by the filter being
    provided. If none of the filters are provided the addon will be
    enabled for all data brought in by the gateway plugin instance.

    Attributes:
        environment_filter (google.cloud.apihub_v1.types.EnvironmentFilter):
            Optional. The filter to apply on the
            resources managed by the gateway plugin
            instance. If provided this filter applies
            environment specific filtering.
    """

    environment_filter: "EnvironmentFilter" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="EnvironmentFilter",
    )


class ApigeeEdgeConfig(proto.Message):
    r"""Configuration for Apigee Edge gateways. Applicability of a
    filter is determined by the filter being provided. If none of
    the filters are provided the addon will be enabled for all data
    brought in by the gateway plugin instance.

    Attributes:
        environment_filter (google.cloud.apihub_v1.types.EnvironmentFilter):
            Optional. The filter to apply on the
            resources managed by the gateway plugin
            instance. If provided this filter applies
            environment specific filtering.
    """

    environment_filter: "EnvironmentFilter" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="EnvironmentFilter",
    )


class ApigeeOPDKConfig(proto.Message):
    r"""Configuration for Apigee OPDK gateways. Applicability of a
    filter is determined by the filter being provided. If none of
    the filters are provided the addon will be enabled for all data
    brought in by the gateway plugin instance.

    Attributes:
        environment_filter (google.cloud.apihub_v1.types.EnvironmentFilter):
            Optional. The filter to apply on the
            resources managed by the gateway plugin
            instance. If provided this filter applies
            environment specific filtering.
    """

    environment_filter: "EnvironmentFilter" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="EnvironmentFilter",
    )


class GatewayPluginAddonConfig(proto.Message):
    r"""Configuration for gateway plugin addons.
    This is used to specify the list of gateway plugin configs for
    which the addon is enabled.

    Attributes:
        gateway_plugin_configs (MutableSequence[google.cloud.apihub_v1.types.GatewayPluginConfig]):
            Required. The list of gateway plugin configs
            for which the addon is enabled. Each gateway
            plugin config should have a unique plugin
            instance.
    """

    gateway_plugin_configs: MutableSequence["GatewayPluginConfig"] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=1,
            message="GatewayPluginConfig",
        )
    )


class AllDataAddonConfig(proto.Message):
    r"""Configuration for addons which act on all data in the API
    hub. This is used to specify if the addon is enabled for all
    data in the API hub.

    Attributes:
        enabled (bool):
            Required. If true, the addon is enabled for
            all data in the API hub.
    """

    enabled: bool = proto.Field(
        proto.BOOL,
        number=1,
    )


class AddonConfig(proto.Message):
    r"""Configuration for the addon.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        gateway_plugin_addon_config (google.cloud.apihub_v1.types.GatewayPluginAddonConfig):
            Configuration for gateway plugin addons.

            This field is a member of `oneof`_ ``config``.
        all_data_addon_config (google.cloud.apihub_v1.types.AllDataAddonConfig):
            Configuration for addons which act on all
            data in the API hub.

            This field is a member of `oneof`_ ``config``.
    """

    gateway_plugin_addon_config: "GatewayPluginAddonConfig" = proto.Field(
        proto.MESSAGE,
        number=1,
        oneof="config",
        message="GatewayPluginAddonConfig",
    )
    all_data_addon_config: "AllDataAddonConfig" = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="config",
        message="AllDataAddonConfig",
    )


class GetAddonRequest(proto.Message):
    r"""The [GetAddon][google.cloud.apihub.v1.ApiHubAddon.GetAddon] method's
    request.

    Attributes:
        name (str):
            Required. The name of the addon to get. Format:
            ``projects/{project}/locations/{location}/addons/{addon}``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ManageAddonConfigRequest(proto.Message):
    r"""The
    [ManageAddonConfig][google.cloud.apihub.v1.ApiHubAddon.ManageAddonConfig]
    method's request.

    Attributes:
        name (str):
            Required. The name of the addon for which the config is to
            be managed. Format:
            ``projects/{project}/locations/{location}/addons/{addon}``.
        config (google.cloud.apihub_v1.types.AddonConfig):
            Required. The config of the addon to be
            managed. This config will replace the config
            present in the addon. The type of the config
            should match the config type already present in
            the addon.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    config: "AddonConfig" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="AddonConfig",
    )


class ListAddonsRequest(proto.Message):
    r"""The [ListAddons][google.cloud.apihub.v1.ApiHubAddon.ListAddons]
    method's request.

    Attributes:
        parent (str):
            Required. The parent resource where this addon will be
            created. Format:
            ``projects/{project}/locations/{location}``.
        filter (str):
            Optional. An expression that filters the list of addons. The
            only supported filter is ``plugin_instance_name``. It can be
            used to filter addons that are enabled for a given plugin
            instance. The format of the filter is
            ``plugin_instance_name = "projects/{project}/locations/{location}/plugins/{plugin}/instances/{instance}"``.
        page_size (int):
            Optional. The maximum number of hub addons to
            return. The service may return fewer than this
            value. If unspecified, at most 50 hub addons
            will be returned. The maximum value is 1000;
            values above 1000 will be coerced to 1000.
        page_token (str):
            Optional. A page token, received from a previous
            ``ListAddons`` call. Provide this to retrieve the subsequent
            page.

            When paginating, all other parameters (except page_size)
            provided to ``ListAddons`` must match the call that provided
            the page token.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    filter: str = proto.Field(
        proto.STRING,
        number=2,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=3,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=4,
    )


class ListAddonsResponse(proto.Message):
    r"""The [ListAddons][google.cloud.apihub.v1.ApiHubAddon.ListAddons]
    method's response.

    Attributes:
        addons (MutableSequence[google.cloud.apihub_v1.types.Addon]):
            The list of addons.
        next_page_token (str):
            A token to retrieve the next page of results,
            or empty if there are no more results in the
            list.
    """

    @property
    def raw_page(self):
        return self

    addons: MutableSequence["Addon"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="Addon",
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


__all__ = tuple(sorted(__protobuf__.manifest))

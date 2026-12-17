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
import abc
from typing import Awaitable, Callable, Dict, Optional, Sequence, Union

import google.api_core
import google.auth  # type: ignore
import google.protobuf
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.longrunning import operations_pb2  # type: ignore
from google.oauth2 import service_account  # type: ignore

from google.ads.admanager_v1 import gapic_version as package_version
from google.ads.admanager_v1.types import (
    proposal_line_item_messages,
    proposal_line_item_service,
)

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class ProposalLineItemServiceTransport(abc.ABC):
    """Abstract transport class for ProposalLineItemService."""

    AUTH_SCOPES = (
        "https://www.googleapis.com/auth/admanager",
        "https://www.googleapis.com/auth/admanager.readonly",
    )

    DEFAULT_HOST: str = "admanager.googleapis.com"

    def __init__(
        self,
        *,
        host: str = DEFAULT_HOST,
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        quota_project_id: Optional[str] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
        always_use_jwt_access: Optional[bool] = False,
        api_audience: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Instantiate the transport.

        Args:
            host (Optional[str]):
                 The hostname to connect to (default: 'admanager.googleapis.com').
            credentials (Optional[google.auth.credentials.Credentials]): The
                authorization credentials to attach to requests. These
                credentials identify the application to the service; if none
                are specified, the client will attempt to ascertain the
                credentials from the environment.
            credentials_file (Optional[str]): Deprecated. A file with credentials that can
                be loaded with :func:`google.auth.load_credentials_from_file`.
                This argument is mutually exclusive with credentials. This argument will be
                removed in the next major version of this library.
            scopes (Optional[Sequence[str]]): A list of scopes.
            quota_project_id (Optional[str]): An optional project to use for billing
                and quota.
            client_info (google.api_core.gapic_v1.client_info.ClientInfo):
                The client info used to send a user-agent string along with
                API requests. If ``None``, then default info will be used.
                Generally, you only need to set this if you're developing
                your own client library.
            always_use_jwt_access (Optional[bool]): Whether self signed JWT should
                be used for service account credentials.
            api_audience (Optional[str]): The intended audience for the API calls
                to the service that will be set when using certain 3rd party
                authentication flows. Audience is typically a resource identifier.
                If not set, the host value will be used as a default.
        """

        # Save the scopes.
        self._scopes = scopes
        if not hasattr(self, "_ignore_credentials"):
            self._ignore_credentials: bool = False

        # If no credentials are provided, then determine the appropriate
        # defaults.
        if credentials and credentials_file:
            raise core_exceptions.DuplicateCredentialArgs(
                "'credentials_file' and 'credentials' are mutually exclusive"
            )

        if credentials_file is not None:
            credentials, _ = google.auth.load_credentials_from_file(
                credentials_file,
                scopes=scopes,
                quota_project_id=quota_project_id,
                default_scopes=self.AUTH_SCOPES,
            )
        elif credentials is None and not self._ignore_credentials:
            credentials, _ = google.auth.default(
                scopes=scopes,
                quota_project_id=quota_project_id,
                default_scopes=self.AUTH_SCOPES,
            )
            # Don't apply audience if the credentials file passed from user.
            if hasattr(credentials, "with_gdch_audience"):
                credentials = credentials.with_gdch_audience(
                    api_audience if api_audience else host
                )

        # If the credentials are service account credentials, then always try to use self signed JWT.
        if (
            always_use_jwt_access
            and isinstance(credentials, service_account.Credentials)
            and hasattr(service_account.Credentials, "with_always_use_jwt_access")
        ):
            credentials = credentials.with_always_use_jwt_access(True)

        # Save the credentials.
        self._credentials = credentials

        # Save the hostname. Default to port 443 (HTTPS) if none is specified.
        if ":" not in host:
            host += ":443"
        self._host = host

        self._wrapped_methods: Dict[Callable, Callable] = {}

    @property
    def host(self):
        return self._host

    def _prep_wrapped_messages(self, client_info):
        # Precompute the wrapped methods.
        self._wrapped_methods = {
            self.get_proposal_line_item: gapic_v1.method.wrap_method(
                self.get_proposal_line_item,
                default_timeout=None,
                client_info=client_info,
            ),
            self.list_proposal_line_items: gapic_v1.method.wrap_method(
                self.list_proposal_line_items,
                default_timeout=None,
                client_info=client_info,
            ),
            self.create_proposal_line_item: gapic_v1.method.wrap_method(
                self.create_proposal_line_item,
                default_timeout=None,
                client_info=client_info,
            ),
            self.batch_create_proposal_line_items: gapic_v1.method.wrap_method(
                self.batch_create_proposal_line_items,
                default_timeout=None,
                client_info=client_info,
            ),
            self.update_proposal_line_item: gapic_v1.method.wrap_method(
                self.update_proposal_line_item,
                default_timeout=None,
                client_info=client_info,
            ),
            self.batch_update_proposal_line_items: gapic_v1.method.wrap_method(
                self.batch_update_proposal_line_items,
                default_timeout=None,
                client_info=client_info,
            ),
            self.batch_archive_proposal_line_items: gapic_v1.method.wrap_method(
                self.batch_archive_proposal_line_items,
                default_timeout=None,
                client_info=client_info,
            ),
            self.batch_unarchive_proposal_line_items: gapic_v1.method.wrap_method(
                self.batch_unarchive_proposal_line_items,
                default_timeout=None,
                client_info=client_info,
            ),
            self.batch_release_proposal_line_items: gapic_v1.method.wrap_method(
                self.batch_release_proposal_line_items,
                default_timeout=None,
                client_info=client_info,
            ),
            self.batch_pause_proposal_line_items: gapic_v1.method.wrap_method(
                self.batch_pause_proposal_line_items,
                default_timeout=None,
                client_info=client_info,
            ),
            self.batch_resume_proposal_line_items: gapic_v1.method.wrap_method(
                self.batch_resume_proposal_line_items,
                default_timeout=None,
                client_info=client_info,
            ),
            self.batch_reserve_proposal_line_items: gapic_v1.method.wrap_method(
                self.batch_reserve_proposal_line_items,
                default_timeout=None,
                client_info=client_info,
            ),
            self.cancel_operation: gapic_v1.method.wrap_method(
                self.cancel_operation,
                default_timeout=None,
                client_info=client_info,
            ),
            self.get_operation: gapic_v1.method.wrap_method(
                self.get_operation,
                default_timeout=None,
                client_info=client_info,
            ),
        }

    def close(self):
        """Closes resources associated with the transport.

        .. warning::
             Only call this method if the transport is NOT shared
             with other clients - this may cause errors in other clients!
        """
        raise NotImplementedError()

    @property
    def get_proposal_line_item(
        self,
    ) -> Callable[
        [proposal_line_item_service.GetProposalLineItemRequest],
        Union[
            proposal_line_item_messages.ProposalLineItem,
            Awaitable[proposal_line_item_messages.ProposalLineItem],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.ListProposalLineItemsRequest],
        Union[
            proposal_line_item_service.ListProposalLineItemsResponse,
            Awaitable[proposal_line_item_service.ListProposalLineItemsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_proposal_line_item(
        self,
    ) -> Callable[
        [proposal_line_item_service.CreateProposalLineItemRequest],
        Union[
            proposal_line_item_messages.ProposalLineItem,
            Awaitable[proposal_line_item_messages.ProposalLineItem],
        ],
    ]:
        raise NotImplementedError()

    @property
    def batch_create_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchCreateProposalLineItemsRequest],
        Union[
            proposal_line_item_service.BatchCreateProposalLineItemsResponse,
            Awaitable[proposal_line_item_service.BatchCreateProposalLineItemsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_proposal_line_item(
        self,
    ) -> Callable[
        [proposal_line_item_service.UpdateProposalLineItemRequest],
        Union[
            proposal_line_item_messages.ProposalLineItem,
            Awaitable[proposal_line_item_messages.ProposalLineItem],
        ],
    ]:
        raise NotImplementedError()

    @property
    def batch_update_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchUpdateProposalLineItemsRequest],
        Union[
            proposal_line_item_service.BatchUpdateProposalLineItemsResponse,
            Awaitable[proposal_line_item_service.BatchUpdateProposalLineItemsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def batch_archive_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchArchiveProposalLineItemsRequest],
        Union[
            proposal_line_item_service.BatchArchiveProposalLineItemsResponse,
            Awaitable[proposal_line_item_service.BatchArchiveProposalLineItemsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def batch_unarchive_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest],
        Union[
            proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse,
            Awaitable[
                proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def batch_release_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchReleaseProposalLineItemsRequest],
        Union[
            proposal_line_item_service.BatchReleaseProposalLineItemsResponse,
            Awaitable[proposal_line_item_service.BatchReleaseProposalLineItemsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def batch_pause_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchPauseProposalLineItemsRequest],
        Union[
            proposal_line_item_service.BatchPauseProposalLineItemsResponse,
            Awaitable[proposal_line_item_service.BatchPauseProposalLineItemsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def batch_resume_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchResumeProposalLineItemsRequest],
        Union[
            proposal_line_item_service.BatchResumeProposalLineItemsResponse,
            Awaitable[proposal_line_item_service.BatchResumeProposalLineItemsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def batch_reserve_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchReserveProposalLineItemsRequest],
        Union[
            proposal_line_item_service.BatchReserveProposalLineItemsResponse,
            Awaitable[proposal_line_item_service.BatchReserveProposalLineItemsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_operation(
        self,
    ) -> Callable[
        [operations_pb2.GetOperationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def cancel_operation(
        self,
    ) -> Callable[
        [operations_pb2.CancelOperationRequest],
        None,
    ]:
        raise NotImplementedError()

    @property
    def kind(self) -> str:
        raise NotImplementedError()


__all__ = ("ProposalLineItemServiceTransport",)

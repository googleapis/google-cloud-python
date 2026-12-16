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
# Generated code. DO NOT EDIT!
#
# Snippet for SubmitOperationalTransaction
# NOTE: This snippet has been automatically generated for illustrative purposes only.
# It may require modifications to work in your environment.

# To install the latest published package dependency, execute the following:
#   python3 -m pip install google-cloud-universalledger


# [START universalledger_v1_generated_UniversalLedger_SubmitOperationalTransaction_async]
# This snippet has been automatically generated and should be regarded as a
# code template only.
# It will require modifications to work:
# - It may require correct/in-range values for request initialization.
# - It may require specifying regional endpoints when creating the service
#   client as shown in:
#   https://googleapis.dev/python/google-api-core/latest/client_options.html
from google.cloud import universalledger_v1


async def sample_submit_operational_transaction():
    # Create a client
    client = universalledger_v1.UniversalLedgerAsyncClient()

    # Initialize request argument(s)
    request = universalledger_v1.SubmitOperationalTransactionRequest(
        endpoint="endpoint_value",
        serialized_signed_operational_transaction=b"serialized_signed_operational_transaction_blob",
    )

    # Make the request
    response = await client.submit_operational_transaction(request=request)

    # Handle the response
    print(response)


# [END universalledger_v1_generated_UniversalLedger_SubmitOperationalTransaction_async]

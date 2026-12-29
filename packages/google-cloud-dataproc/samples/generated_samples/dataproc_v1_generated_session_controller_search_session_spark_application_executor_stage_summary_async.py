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
# Snippet for SearchSessionSparkApplicationExecutorStageSummary
# NOTE: This snippet has been automatically generated for illustrative purposes only.
# It may require modifications to work in your environment.

# To install the latest published package dependency, execute the following:
#   python3 -m pip install google-cloud-dataproc


# [START dataproc_v1_generated_SessionController_SearchSessionSparkApplicationExecutorStageSummary_async]
# This snippet has been automatically generated and should be regarded as a
# code template only.
# It will require modifications to work:
# - It may require correct/in-range values for request initialization.
# - It may require specifying regional endpoints when creating the service
#   client as shown in:
#   https://googleapis.dev/python/google-api-core/latest/client_options.html
from google.cloud import dataproc_v1


async def sample_search_session_spark_application_executor_stage_summary():
    # Create a client
    client = dataproc_v1.SessionControllerAsyncClient()

    # Initialize request argument(s)
    request = dataproc_v1.SearchSessionSparkApplicationExecutorStageSummaryRequest(
        name="name_value",
        parent="parent_value",
        stage_id=832,
        stage_attempt_id=1694,
    )

    # Make the request
    page_result = client.search_session_spark_application_executor_stage_summary(
        request=request
    )

    # Handle the response
    async for response in page_result:
        print(response)


# [END dataproc_v1_generated_SessionController_SearchSessionSparkApplicationExecutorStageSummary_async]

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
# Snippet for ConfigureAndDeployServer
# NOTE: This snippet has been automatically generated for illustrative purposes only.
# It may require modifications to work in your environment.

# To install the latest published package dependency, execute the following:
#   python3 -m pip install google-cloud-apihub


# [START apihub_v1_generated_ApiHub_ConfigureAndDeployServer_async]
# This snippet has been automatically generated and should be regarded as a
# code template only.
# It will require modifications to work:
# - It may require correct/in-range values for request initialization.
# - It may require specifying regional endpoints when creating the service
#   client as shown in:
#   https://googleapis.dev/python/google-api-core/latest/client_options.html
from google.cloud import apihub_v1


async def sample_configure_and_deploy_server():
    # Create a client
    client = apihub_v1.ApiHubAsyncClient()

    # Initialize request argument(s)
    mcp_server_config = apihub_v1.McpServerConfig()
    mcp_server_config.apigee_x_target_details.environment = "environment_value"
    mcp_server_config.apigee_x_target_details.proxy = "proxy_value"
    mcp_server_config.apigee_x_target_details.target_project = "target_project_value"
    mcp_server_config.tools.tool_id = "tool_id_value"
    mcp_server_config.tools.description = "description_value"
    mcp_server_config.tools.operation.operation = "operation_value"

    request = apihub_v1.ConfigureAndDeployServerRequest(
        mcp_server_config=mcp_server_config,
        parent="parent_value",
    )

    # Make the request
    operation = await client.configure_and_deploy_server(request=request)

    print("Waiting for operation to complete...")

    response = await operation.result()

    # Handle the response
    print(response)


# [END apihub_v1_generated_ApiHub_ConfigureAndDeployServer_async]

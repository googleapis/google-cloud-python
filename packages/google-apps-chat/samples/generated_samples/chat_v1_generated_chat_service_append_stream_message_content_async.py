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
# Snippet for AppendStreamMessageContent
# NOTE: This snippet has been automatically generated for illustrative purposes only.
# It may require modifications to work in your environment.

# To install the latest published package dependency, execute the following:
#   python3 -m pip install google-apps-chat


# [START chat_v1_generated_ChatService_AppendStreamMessageContent_async]
# This snippet has been automatically generated and should be regarded as a
# code template only.
# It will require modifications to work:
# - It may require correct/in-range values for request initialization.
# - It may require specifying regional endpoints when creating the service
#   client as shown in:
#   https://googleapis.dev/python/google-api-core/latest/client_options.html
from google.apps import chat_v1


async def sample_append_stream_message_content():
    # Create a client
    client = chat_v1.ChatServiceAsyncClient()

    # Initialize request argument(s)
    stream_content_chunks = chat_v1.StreamContentChunk()
    stream_content_chunks.text = "text_value"

    request = chat_v1.AppendStreamMessageContentRequest(
        name="name_value",
        chunk_token="chunk_token_value",
        stream_content_chunks=stream_content_chunks,
    )

    # Make the request
    response = await client.append_stream_message_content(request=request)

    # Handle the response
    print(response)


# [END chat_v1_generated_ChatService_AppendStreamMessageContent_async]

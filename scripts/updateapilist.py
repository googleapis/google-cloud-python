# Copyright 2020 Google LLC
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

"""This script is used to synthesize generated parts of this library."""

import json
import requests
import logging
from pathlib import Path
from typing import List, Optional

# Configure logging to output messages to console
logging.basicConfig(level=logging.INFO)  # Set the desired logging level

import re

RAW_CONTENT_BASE_URL = "https://raw.githubusercontent.com"
SPLIT_REPO_PATH_FORMAT = "{repo_slug}/main"
REPO_METADATA_FILENAME = ".repo-metadata.json"

# SPLIT_REPOS lists client libraries still maintained outside the monorepo.
SPLIT_REPOS = [
    "googleapis/python-aiplatform",
]


# MONO_REPO defines the name of the mono repository for Python.
MONO_REPO = "googleapis/google-cloud-python"

# EXCLUDED_PACKAGES lists the packages that need to be excluded.
EXCLUDED_PACKAGES = [
    # core libraries
    "google-api-core",
    "google-cloud-core",
    # proto only packages
    "googleapis-common-protos",
    # testing utilities
    "google-cloud-testutils",
]

# GITHUB_ISSUES defines the issues URL for a repository on GitHub.
GITHUB_ISSUES = "https://github.com/{repo}/issues"

# BASE_ISSUE_TRACKER defines the base URL for issue tracker.
BASE_ISSUE_TRACKER = "https://issuetracker.google.com"

# This issue-tracker component is part of some saved searches for listing API-side issues.
# However, when we construct URLs for filing new issues (which in some cases we do by analyzing
# the query string for a saved search), we want to ensure we DON'T file a new issue against
# this generic component but against a more specific one.
GENERIC_ISSUE_TRACKER_COMPONENT = "187065"

# This sentinel value is used to mark cache fields that have not been computed yet.
NOT_COMPUTED = -1

class CloudClient:
    repo: str = None
    title: str = None
    release_level: str = None
    distribution_name: str = None
    issue_tracker: str = None


    def __init__(self, repo: dict):
        self.repo = repo["repo"]
        # For now, strip out "Google Cloud" to standardize the titles
        name = repo.get("name_pretty") or repo["distribution_name"]
        self.title = name.replace("Google ", "").replace("Cloud ", "")
        self.release_level = repo["release_level"]
        self.distribution_name = repo["distribution_name"]
        self.issue_tracker = repo.get("issue_tracker")
        self._cached_component_id = NOT_COMPUTED
        self._cached_template_id = NOT_COMPUTED
        self._cached_saved_search_id = NOT_COMPUTED
    
    @property
    def saved_search_id(self):
        if self._cached_saved_search_id != NOT_COMPUTED:
            return self._cached_saved_search_id
        if not self.issue_tracker:
            self._cached_saved_search_id = None
        else:
            match = re.search(r'savedsearches/(\d+)', self.issue_tracker)
            self._cached_saved_search_id = match.group(1) if match else None
        return self._cached_saved_search_id
    
    @property
    def saved_search_response_text(self):
        if not self.saved_search_id:
            return None
        url = f"{BASE_ISSUE_TRACKER}/action/saved_searches/{self.saved_search_id}"
        response = _fetch_response(url)
        return response.text if response else None

    @property
    def issue_tracker_component_id(self):
        if self._cached_component_id != NOT_COMPUTED:
            return self._cached_component_id
        
        # First, check if the issue tracker is a saved search:
        query_string = self.saved_search_response_text or self.issue_tracker
        if not query_string:
            self._cached_component_id = None
        else:
            # Try to match 'component=' in the query string
            query_match = re.search(r'\bcomponent=(\d+)', query_string)
            if query_match:
                self._cached_component_id = query_match.group(1)
            else:
                # If not found, try to match 'componentid:' in the query string
                query_match = re.findall(r'\bcomponentid:(\d+)', query_string)
                for component_id in query_match:
                    if component_id == GENERIC_ISSUE_TRACKER_COMPONENT:
                        continue
                    if self._cached_component_id != NOT_COMPUTED:
                        self._cached_component_id = None
                        logging.error(f"More than one component ID found for issue tracker: {self.issue_tracker}")
                        break
                    self._cached_component_id = component_id
                self._cached_component_id = self._cached_component_id if self._cached_component_id != NOT_COMPUTED else None
        return self._cached_component_id
    
    @property
    def issue_tracker_template_id(self):
        if self._cached_template_id != NOT_COMPUTED:
            return self._cached_template_id
        if not self.issue_tracker:
            self._cached_template_id =  None
        else:
            match = re.search(r'(?:\?|&)template=(\d+)', self.issue_tracker)
            self._cached_template_id = match.group(1) if match else None
        return self._cached_template_id
    
    @property
    def show_client_issues(self):
        return GITHUB_ISSUES.format(repo=self.repo)
    
    @property
    def file_api_issue(self):
        if self.issue_tracker_component_id:
            link = f"{BASE_ISSUE_TRACKER}/issues/new?component={self.issue_tracker_component_id}"
            if self.issue_tracker_template_id:
                link += f"&template={self.issue_tracker_template_id}"
            return link
        return None
    
    @property
    def show_api_issues(self):
        if self.saved_search_id:
            # Return the original issue_tracker content, which already links to the saved search.
            return self.issue_tracker
        elif self.issue_tracker_component_id:
            return f"{BASE_ISSUE_TRACKER}/issues?q=componentid:{self.issue_tracker_component_id}"
        return None

    # For sorting, we want to sort by release level, then API pretty_name
    def __lt__(self, other):
        if self.release_level == other.release_level:
            return self.title < other.title

        return other.release_level < self.release_level

    def __repr__(self):
        return repr((self.release_level, self.title))


def _fetch_response(url: str, headers:dict = None, params:Optional[dict] = None) -> Optional[requests.Response]:
    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response
    except requests.RequestException as e:
        logging.error(f"Request failed for URL {url}: {e}")
        return None

def replace_content_in_readme(content_rows: List[str]) -> None:
    START_MARKER = ".. API_TABLE_START"
    END_MARKER = ".. API_TABLE_END"
    newlines = []
    repl_open = False
    with open("README.rst", "r") as f:
        for line in f:
            if not repl_open:
                newlines.append(line)

            if line.startswith(START_MARKER):
                repl_open = True
                newlines = newlines + content_rows
            elif line.startswith(END_MARKER):
                newlines.append("\n")
                newlines.append(line)
                repl_open = False

    with open("README.rst", "w") as f:
        for line in newlines:
            f.write(line)


def client_row(client: CloudClient) -> str:
    pypi_badge = f""".. |PyPI-{client.distribution_name}| image:: https://img.shields.io/pypi/v/{client.distribution_name}.svg
     :target: https://pypi.org/project/{client.distribution_name}\n"""
    
    url = f"https://github.com/{client.repo}"
    if client.repo == MONO_REPO:
        url += f"/tree/main/packages/{client.distribution_name}"
    _show_api_issues = client.show_api_issues
    _file_api_issue = client.file_api_issue
    content_row = [
        f"   * - `{client.title} <{url}>`_\n",
        f"     - {client.release_level}\n",
        f"     - |PyPI-{client.distribution_name}|\n",
        f"     - `API Issues <{_show_api_issues}>`_\n" if _show_api_issues else "     -\n",
        f"     - `File an API Issue <{_file_api_issue}>`_\n" if _file_api_issue else "     -\n",
        f"     - `Client Library Issues <{client.show_client_issues}>`_\n"
    ]

    return (content_row, pypi_badge)


def generate_table_contents(clients: List[CloudClient]) -> List[str]:
    content_rows = [
        "\n",
        ".. list-table::\n",
        "   :header-rows: 1\n",
        "\n",
        "   * - Client\n",
        "     - Release Level\n",
        "     - Version\n",
        "     - API Issues\n",
        "     - File an API Issue\n",
        "     - Client Library Issues\n",
    ]

    pypi_links = ["\n"]
    for client in clients:
        content_row, pypi_link = client_row(client)
        content_rows += content_row
        pypi_links.append(pypi_link)

    return content_rows + pypi_links


def mono_repo_clients() -> List[CloudClient]:
    # all mono repo clients
    packages = sorted(Path("packages").glob(f"*/{REPO_METADATA_FILENAME}"))
    if not packages:
        raise RuntimeError("No package metadata found. Run from a full checkout.")
    metadata = (json.loads(path.read_text(encoding="utf-8")) for path in packages)
    return [
        CloudClient(repo) for repo in metadata
        if repo["distribution_name"] not in EXCLUDED_PACKAGES
    ]


def split_repo_clients() -> List[CloudClient]:
    clients = []
    # Fail before rewriting the table if a standalone library is unavailable.
    for repo in SPLIT_REPOS:
        path = SPLIT_REPO_PATH_FORMAT.format(repo_slug=repo)
        url = f"{RAW_CONTENT_BASE_URL}/{path}/{REPO_METADATA_FILENAME}"
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        clients.append(CloudClient(response.json()))

    return clients


def all_clients() -> List[CloudClient]:
    return mono_repo_clients() + split_repo_clients()


def main() -> None:
    clients = sorted(all_clients())
    replace_content_in_readme(generate_table_contents(clients))


if __name__ == "__main__":
    main()

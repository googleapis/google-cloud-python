Authentication
==============

.. contents:: Table of Contents
    :local:
    :depth: 1

Before you begin, you must create a Google Cloud Platform project. Use the
`BigQuery sandbox <https://cloud.google.com/bigquery/docs/sandbox>`__ to try
the service for free.

pandas-gbq `authenticates with the Google BigQuery service
<https://cloud.google.com/bigquery/docs/authentication>`_ via OAuth 2.0. Use
the ``credentials`` argument to explicitly pass in Google
:class:`~google.auth.credentials.Credentials`.

.. _authentication:

Default Authentication Methods
------------------------------

If the ``credentials`` parameter is not set, pandas-gbq tries the following
authentication methods:

1. In-memory, cached credentials at ``pandas_gbq.context.credentials``. See
   :attr:`pandas_gbq.Context.credentials` for details.

   .. code:: python

       import pandas_gbq

       credentials = ...  # From google-auth or pydata-google-auth library.

       # Update the in-memory credentials cache (added in pandas-gbq 0.7.0).
       pandas_gbq.context.credentials = credentials
       pandas_gbq.context.project = "your-project-id"

       # The credentials and project_id arguments can be omitted.
       df = pandas_gbq.read_gbq("SELECT my_col FROM `my_dataset.my_table`")

2. If running on `Google Colab <https://colab.research.google.com/>`_,
   pandas-gbq attempts to authenticate with the
   ``google.colab.auth.authenticate_user()`` method. See the `Getting started
   with BigQuery on Colab notebook
   <https://colab.research.google.com/notebooks/bigquery.ipynb>`_ for an
   example of using this authentication method with other libraries that use
   Google BigQuery.

   .. note::

      To use Colab authentication, install version 1.8.0 or later of the
      ``pydata-google-auth`` package.

3. Application Default Credentials via the :func:`google.auth.default`
   function.

   .. note::

       If pandas-gbq can obtain default credentials but those credentials
       cannot be used to query BigQuery, pandas-gbq will also try obtaining
       user account credentials.

       A common problem with default credentials when running on Google
       Compute Engine is that the VM does not have sufficient `access scopes
       <https://cloud.google.com/compute/docs/access/service-accounts#accesscopesiam>`_
       to query BigQuery.

4. User account credentials.

   pandas-gbq loads cached credentials from a hidden user folder on the
   operating system.

   Windows
       ``%APPDATA%\pandas_gbq\bigquery_credentials.dat``

   Linux/Mac/Unix
       ``~/.config/pandas_gbq/bigquery_credentials.dat``

   If pandas-gbq does not find cached credentials, it prompts you to open a
   web browser, where you can grant pandas-gbq permissions to access your
   cloud resources. These credentials are only used locally. See the
   :doc:`privacy policy <../privacy>` for details.


Authenticating with a Service Account
--------------------------------------

Using service account credentials is particularly useful when working on
remote servers without access to user input.

Create a service account key via the `service account key creation page
<https://console.cloud.google.com/apis/credentials/serviceaccountkey>`_ in
the Google Cloud Platform Console. Select the JSON key type and download the
key file.

To use service account credentials, set the ``credentials`` parameter to the result of a call to:

* :func:`google.oauth2.service_account.Credentials.from_service_account_file`,
    which accepts a file path to the JSON file.

    .. code:: python

        from google.oauth2 import service_account
        import pandas_gbq

        credentials = service_account.Credentials.from_service_account_file(
            'path/to/key.json',
        )
        df = pandas_gbq.read_gbq(sql, project_id="YOUR-PROJECT-ID", credentials=credentials)

* :func:`google.oauth2.service_account.Credentials.from_service_account_info`,
    which accepts a dictionary corresponding to the JSON file contents.

    .. code:: python

        from google.oauth2 import service_account
        import pandas_gbq

        credentials = service_account.Credentials.from_service_account_info(
            {
                "type": "service_account",
                "project_id": "YOUR-PROJECT-ID",
                "private_key_id": "6747200734a1f2b9d8d62fc0b9414c5f2461db0e",
                "private_key": "-----BEGIN PRIVATE KEY-----\nM...I==\n-----END PRIVATE KEY-----\n",
                "client_email": "service-account@YOUR-PROJECT-ID.iam.gserviceaccount.com",
                "client_id": "12345678900001",
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://accounts.google.com/o/oauth2/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "client_x509_cert_url": "https://www.googleapis.com/...iam.gserviceaccount.com"
            },
        )
        df = pandas_gbq.read_gbq(sql, project_id="YOUR-PROJECT-ID", credentials=credentials)

Alternatively, you can set ``GOOGLE_APPLICATION_CREDENTIALS`` environment variable to the
full path to the JSON file.

.. code-block:: shell

   $ export GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json

Use the :func:`~google.oauth2.service_account.Credentials.with_scopes` method
to use authorize with specific OAuth2 scopes, which may be required in
queries to federated data sources such as Google Sheets.

.. code:: python

   credentials = ...
   credentials = credentials.with_scopes(
       [
           'https://www.googleapis.com/auth/drive',
           'https://www.googleapis.com/auth/cloud-platform',
       ],
   )
   df = pandas_gbq.read_gbq(..., credentials=credentials)

See the `Getting started with authentication on Google Cloud Platform
<https://cloud.google.com/docs/authentication/getting-started>`_ guide and
`Google Auth Library User Guide
<https://google-auth.readthedocs.io/en/latest/user-guide.html>`_ for more information
on service accounts.

.. _authentication-user:

Authenticating with a User Account
----------------------------------

Use the `pydata-google-auth <https://pydata-google-auth.readthedocs.io/>`__
library to authenticate with a user account (i.e. a G Suite or Gmail
account). The :func:`pydata_google_auth.get_user_credentials` function loads
credentials from a cache on disk or initiates an OAuth 2.0 flow if cached
credentials are not found.

.. code:: python

   import pandas_gbq
   import pydata_google_auth

   SCOPES = [
       'https://www.googleapis.com/auth/cloud-platform',
       'https://www.googleapis.com/auth/drive',
   ]

   credentials = pydata_google_auth.get_user_credentials(
       SCOPES,
       # Note, this doesn't work if you're running from a notebook on a
       # remote server, such as over SSH or with Google Colab. In those cases,
       # install the gcloud command line interface and authenticate with the
       # `gcloud auth application-default login --no-browser` command.
       use_local_webserver=True,
   )

   df = pandas_gbq.read_gbq(
       "SELECT my_col FROM `my_dataset.my_table`",
       project_id='YOUR-PROJECT-ID',
       credentials=credentials,
   )

.. warning::

   Do not store credentials on disk when using shared computing resources
   such as a GCE VM or Colab notebook. Use the
   :data:`pydata_google_auth.cache.NOOP` cache to avoid writing credentials
   to disk.

   .. code:: python

      import pydata_google_auth.cache

      credentials = pydata_google_auth.get_user_credentials(
          SCOPES,
          # Use the NOOP cache to avoid writing credentials to disk.
          credentials_cache=pydata_google_auth.cache.NOOP,
          use_local_webserver=True,
      )

Additional information on the user credentials authentication mechanism
can be found in the `Google Cloud authentication guide
<https://cloud.google.com/docs/authentication/end-user>`__.

Authenticating in Headless or Remote Environments
-------------------------------------------------

When running on a remote server, SSH session, or container where a local web
browser cannot reach ``localhost``, use one of the following recommended
authentication methods instead of ``auth_local_webserver=False`` (which is
deprecated and will be removed in a future release):

1. **Application Default Credentials with the gcloud CLI (recommended):**
   Run the following command on the remote machine and follow the remote
   bootstrap prompts on a machine with a browser:

   .. code-block:: shell

      $ gcloud auth application-default login --no-browser

   ``pandas-gbq`` automatically discovers Application Default Credentials
   before falling back to interactive user OAuth.

2. **Service accounts or Workload Identity Federation:**
   For non-interactive servers, CI/CD, and containers, attach a service
   account, configure Workload Identity Federation, set
   ``GOOGLE_APPLICATION_CREDENTIALS``, or pass explicit ``credentials``.

3. **Google Colab:**
   ``pandas-gbq`` automatically uses native Colab authentication
   (``google.colab.auth.authenticate_user()``) when running in Colab.

Authenticating from Highly Constrained Development Environments
---------------------------------------------------------------

.. warning::

   The legacy ``auth_local_webserver=False`` and ``auth_redirect_uri``
   workflows described in the constrained-environment guide are deprecated and
   will be removed in a future release due to OAuth security risks. Prefer the
   methods in `Authenticating in Headless or Remote Environments`_ above.

The instructions above may not be adequate for users who are working in
a *highly constrained development environment*:

Highly constrained development environments typically prevent users from using
the `Default Authentication Methods` and are generally characterized by one or
more of the following circumstances:

* There are limitations on what you can install on the development environment
  (i.e. you can't install ``gcloud``).
* You don't have access to a graphical user interface (i.e. you are remotely
  SSH'ed into a headless server and don't have access to a browser to complete
  the authentication process used in the default login workflow) .
* The code is being executed in a typical data science context: using a Jupyter
  (or similar) notebook.

If the conditions above apply to you, your needs may be better served
by the content in the `Authentication (Highly Constrained Development Environment)
<authentication_highly_constrained_environments.html>`_ section.

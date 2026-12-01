.. image:: https://lh3.googleusercontent.com/KaU6SyiIpDKe4tyGPgt7yzGVTsfMqBvP9bL24o_4M58puYDO-nY8-BazrNk3RyhRFJA
   :alt: gcloud CLI logo
   :class: logo

Sign in to BigQuery
===================

.. warning::

   This copy-paste OAuth redirect flow (``auth_local_webserver=False`` /
   ``auth_redirect_uri``) is deprecated and will be removed in a future release
   of ``pandas-gbq``. Use ``auth_local_webserver=True`` (the default) locally,
   or authenticate headless environments with
   ``gcloud auth application-default login --no-browser``.

You are seeing this page because you are attempting to access BigQuery via one 
of several possible methods, including: 
  
  * the ``pandas_gbq`` library (https://github.com/googleapis/python-bigquery-pandas)

  OR a ``pandas`` library helper function such as:
  
  * ``pandas.DataFrame.to_gbq()``
  * ``pandas.read_gbq()``

from this or another machine. If this is not the case, close this tab.

Enter the following verification code in the CommandLine Interface (CLI) on the
machine you want to log into. This is a credential **similar to your password**
and should not be shared with others.


.. raw:: html

   <script type="text/javascript">
     window.addEventListener( "load", onloadoauthcode )
   </script>

   <div>
      <code class="auth-code"></code>
   </div>
   <br>
   <button class="copy" aria-live="assertive">Copy</button>

.. hint::

   You can close this tab when you’re done.

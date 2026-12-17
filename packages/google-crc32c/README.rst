google-crc32c
=============

|GA| |pypi| |versions|

.. |GA| image:: https://img.shields.io/badge/support-GA-gold.svg
   :alt: General availability
.. |pypi| image:: https://img.shields.io/pypi/v/google-crc32c.svg
   :target: https://pypi.org/project/google-crc32c/
   :alt: PyPI version
.. |versions| image:: https://img.shields.io/pypi/pyversions/google-crc32c.svg
   :target: https://pypi.org/project/google-crc32c/
   :alt: Supported Python versions

This package wraps the hardware-accelerated implementation of the CRC32C
hashing algorithm in `google/crc32c`_.

.. _google/crc32c: https://github.com/google/crc32c

Published wheels
----------------

The package is distributed as source and as wheels for all supported CPython
versions (see `setup.cfg`_). Check the `files on PyPI`_ for the wheels
available for your Python version and platform.

- **Linux** - ``manylinux2014`` wheels for ``x86_64`` and ``aarch64``.
  Support for ``manylinux1`` on ``x86_64`` has ended (see `manylinux issue 994`_).
- **macOS** - ``x86_64`` and ``arm64``.
- **Windows** - ``win_amd64``.

If no wheel is available for your platform, you need a C toolchain to
compile the native extension. See the `wheel build instructions`_.

.. _setup.cfg: https://github.com/googleapis/google-cloud-python/blob/main/packages/google-crc32c/setup.cfg
.. _files on PyPI: https://pypi.org/project/google-crc32c/#files
.. _manylinux issue 994: https://github.com/pypa/manylinux/issues/994
.. _wheel build instructions: https://github.com/googleapis/google-cloud-python/blob/main/packages/google-crc32c/BUILDING.md

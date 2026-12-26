# Changelog

[PyPI History][1]

[1]: https://pypi.org/project/google-cloud-bare-metal-solution/#history

## [1.15.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.15.0...google-cloud-bare-metal-solution-v1.15.1) (2026-12-26)


### Documentation

* drop redundant Supported Python Versions section from generated READMEs ([#19658](https://github.com/googleapis/google-cloud-python/issues/19658)) ([f097684](https://github.com/googleapis/google-cloud-python/commit/f09768472b8e17ba917c4f1d8f6e1ea7da36e07d))

## [1.15.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.14.0...google-cloud-bare-metal-solution-v1.15.0) (2026-10-01)


### Features

* declare Python3.15 support ([8775794](https://github.com/googleapis/google-cloud-python/commit/8775794508e17150023c8e7152543410014458bf))

## [1.14.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.13.0...google-cloud-bare-metal-solution-v1.14.0) (2026-06-02)


### Features

* regenerate google-cloud-b packages (#17090) ([77d4fcc15d1a6d96adb5f2765ecd0fcc47e478bd](https://github.com/googleapis/google-cloud-python/commit/77d4fcc15d1a6d96adb5f2765ecd0fcc47e478bd))

## [1.13.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.12.0...google-cloud-bare-metal-solution-v1.13.0) (2026-03-26)


### Features

* Allow Protobuf 7.x ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* update image to us-central1-docker.pkg.dev/cloud-sdk-librarian-prod/images-prod/python-librarian-generator@sha256:f5426423676c75008c2135037e7b98f78cbb99f78b3c46fe043b6897be92d836 ([3654fe76d755dd8db62ece81d5770ec58b3624df](https://github.com/googleapis/google-cloud-python/commit/3654fe76d755dd8db62ece81d5770ec58b3624df))


### Bug Fixes

* Require Python 3.9 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Require google-api-core >= 2.11.0 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Improve type checking ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))

## [1.12.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.11.0...google-cloud-bare-metal-solution-v1.12.0) (2026-01-08)


### Features

* auto-enable mTLS when supported certificates are detected ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))
* check Python and dependency versions in generated GAPICs ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))

## [1.11.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.10.3...google-cloud-bare-metal-solution-v1.11.0) (2025-10-16)


### Features

* Add support for Python 3.14  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))


### Bug Fixes

* Deprecate credentials_file argument  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))

## [1.10.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.10.2...google-cloud-bare-metal-solution-v1.10.3) (2025-06-11)


### Documentation

* Update import statement example in README ([eea9e6f](https://github.com/googleapis/google-cloud-python/commit/eea9e6f798406fec17a17dfd71e40fbeea42cf6a))

## [1.10.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.10.1...google-cloud-bare-metal-solution-v1.10.2) (2025-03-15)


### Bug Fixes

* [Many APIs] Allow Protobuf 6.x ([3a85796](https://github.com/googleapis/google-cloud-python/commit/3a85796774ebf728cbc9e82dc536316530ac78c1))
* remove setup.cfg configuration for creating universal wheels ([#13659](https://github.com/googleapis/google-cloud-python/issues/13659)) ([59bfd42](https://github.com/googleapis/google-cloud-python/commit/59bfd42cf8a2eaeed696a7504890bce5aae815ce))

## [1.10.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.10.0...google-cloud-bare-metal-solution-v1.10.1) (2025-02-18)


### Bug Fixes

* **deps:** Require grpc-google-iam-v1&gt;=0.14.0 ([4571dff](https://github.com/googleapis/google-cloud-python/commit/4571dff9614843c6944c8568bd234c6ac5197218))

## [1.10.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.9.0...google-cloud-bare-metal-solution-v1.10.0) (2025-02-12)


### Features

* Add REST Interceptors which support reading metadata ([b1c3ce8](https://github.com/googleapis/google-cloud-python/commit/b1c3ce8b271e9d22afabcde054e81dcedae6b0ef))
* Add support for reading selective GAPIC generation methods from service YAML ([b1c3ce8](https://github.com/googleapis/google-cloud-python/commit/b1c3ce8b271e9d22afabcde054e81dcedae6b0ef))

## [1.9.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.8.1...google-cloud-bare-metal-solution-v1.9.0) (2024-12-12)


### Features

* Add support for opt-in debug logging ([e31cbb0](https://github.com/googleapis/google-cloud-python/commit/e31cbb0e11ab2cb093411005682c2fa2c38e787c))


### Bug Fixes

* Fix typing issue with gRPC metadata when key ends in -bin ([e31cbb0](https://github.com/googleapis/google-cloud-python/commit/e31cbb0e11ab2cb093411005682c2fa2c38e787c))

## [1.8.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.8.0...google-cloud-bare-metal-solution-v1.8.1) (2024-10-31)


### Bug Fixes

* disable universe-domain validation ([4ed4108](https://github.com/googleapis/google-cloud-python/commit/4ed41088ab3cbadfe4de7fa170f172666015ed24))

## [1.8.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.7.5...google-cloud-bare-metal-solution-v1.8.0) (2024-10-24)


### Features

* Add support for Python 3.13 ([#13200](https://github.com/googleapis/google-cloud-python/issues/13200)) ([19dc048](https://github.com/googleapis/google-cloud-python/commit/19dc0485852406b90743297bcf257020e6012593))

## [1.7.5](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.7.4...google-cloud-bare-metal-solution-v1.7.5) (2024-07-30)


### Bug Fixes

* Retry and timeout values do not propagate in requests during pagination ([6e83a37](https://github.com/googleapis/google-cloud-python/commit/6e83a37612d9eb951cb0ef1e372ef4241f8afa59))

## [1.7.4](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.7.3...google-cloud-bare-metal-solution-v1.7.4) (2024-07-08)


### Bug Fixes

* Allow Protobuf 5.x ([#12864](https://github.com/googleapis/google-cloud-python/issues/12864)) ([728b307](https://github.com/googleapis/google-cloud-python/commit/728b307ed0cc497685507a219e913f002f097132))

## [1.7.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.7.2...google-cloud-bare-metal-solution-v1.7.3) (2024-03-05)


### Bug Fixes

* **deps:** Exclude google-auth 2.24.0 and 2.25.0 ([#12382](https://github.com/googleapis/google-cloud-python/issues/12382)) ([d5db265](https://github.com/googleapis/google-cloud-python/commit/d5db2656c011be2264bd778244caf8e23d288c75))

## [1.7.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.7.1...google-cloud-bare-metal-solution-v1.7.2) (2024-02-22)


### Bug Fixes

* [Many APIs] fix `ValueError` in `test__validate_universe_domain` ([#12280](https://github.com/googleapis/google-cloud-python/issues/12280)) ([2d75d0e](https://github.com/googleapis/google-cloud-python/commit/2d75d0e67ca4cccddc688bd37c14ac80564a2e65))
* **deps:** [Many APIs] Require `google-api-core&gt;=1.34.1` ([#12304](https://github.com/googleapis/google-cloud-python/issues/12304)) ([c52e0cd](https://github.com/googleapis/google-cloud-python/commit/c52e0cdbddf44c96f642d8d596c5413c4006ba82))

## [1.7.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.7.0...google-cloud-bare-metal-solution-v1.7.1) (2024-02-06)


### Bug Fixes

* Add google-auth as a direct dependency ([8465244](https://github.com/googleapis/google-cloud-python/commit/8465244deff230202eebab526092c780c6b60f4e))
* Add staticmethod decorator to _get_client_cert_source and _get_api_endpoint ([8465244](https://github.com/googleapis/google-cloud-python/commit/8465244deff230202eebab526092c780c6b60f4e))
* Resolve AttributeError 'Credentials' object has no attribute 'universe_domain' ([8465244](https://github.com/googleapis/google-cloud-python/commit/8465244deff230202eebab526092c780c6b60f4e))

## [1.7.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.6.0...google-cloud-bare-metal-solution-v1.7.0) (2024-02-01)


### Features

* Allow users to explicitly configure universe domain ([a0392ee](https://github.com/googleapis/google-cloud-python/commit/a0392eeb59fcc6ea7c55283110b92aa24a4d40a0))

## [1.6.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.5.1...google-cloud-bare-metal-solution-v1.6.0) (2023-12-07)


### Features

* Add support for python 3.12 ([ea6cfc2](https://github.com/googleapis/google-cloud-python/commit/ea6cfc2f86e77757b8cb05f7fd0d9c0b7ccaf7cf))
* Introduce compatibility with native namespace packages ([ea6cfc2](https://github.com/googleapis/google-cloud-python/commit/ea6cfc2f86e77757b8cb05f7fd0d9c0b7ccaf7cf))


### Bug Fixes

* Require proto-plus &gt;= 1.22.3 ([ea6cfc2](https://github.com/googleapis/google-cloud-python/commit/ea6cfc2f86e77757b8cb05f7fd0d9c0b7ccaf7cf))
* Use `retry_async` instead of `retry` in async client ([ea6cfc2](https://github.com/googleapis/google-cloud-python/commit/ea6cfc2f86e77757b8cb05f7fd0d9c0b7ccaf7cf))

## [1.5.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.5.0...google-cloud-bare-metal-solution-v1.5.1) (2023-09-30)


### Documentation

* Minor formatting ([#11630](https://github.com/googleapis/google-cloud-python/issues/11630)) ([b176996](https://github.com/googleapis/google-cloud-python/commit/b176996309cb5b3e9c257caaebde8884bd556824))

## [1.5.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.4.2...google-cloud-bare-metal-solution-v1.5.0) (2023-08-31)


### Features

* Add new Instance state values ([72b4fc5](https://github.com/googleapis/google-cloud-python/commit/72b4fc5d5dced9491cae99a228dbc7604474dbe3))
* Add NFSShare resource and methods ([72b4fc5](https://github.com/googleapis/google-cloud-python/commit/72b4fc5d5dced9491cae99a228dbc7604474dbe3))
* Add OsImage resource and methods ([72b4fc5](https://github.com/googleapis/google-cloud-python/commit/72b4fc5d5dced9491cae99a228dbc7604474dbe3))
* Add ProvisioningConfig resource and methods ([72b4fc5](https://github.com/googleapis/google-cloud-python/commit/72b4fc5d5dced9491cae99a228dbc7604474dbe3))
* Add RPC EvictLun ([72b4fc5](https://github.com/googleapis/google-cloud-python/commit/72b4fc5d5dced9491cae99a228dbc7604474dbe3))
* Add RPCs Enable/Disable InteractiveSerialConsole ([72b4fc5](https://github.com/googleapis/google-cloud-python/commit/72b4fc5d5dced9491cae99a228dbc7604474dbe3))
* Add RPCs Rename/Evict Volume ([72b4fc5](https://github.com/googleapis/google-cloud-python/commit/72b4fc5d5dced9491cae99a228dbc7604474dbe3))
* Add several new resources and RPCs ([72b4fc5](https://github.com/googleapis/google-cloud-python/commit/72b4fc5d5dced9491cae99a228dbc7604474dbe3))
* Add SSHKey resource and methods ([72b4fc5](https://github.com/googleapis/google-cloud-python/commit/72b4fc5d5dced9491cae99a228dbc7604474dbe3))
* Add VolumeSnapshot resource and methods ([72b4fc5](https://github.com/googleapis/google-cloud-python/commit/72b4fc5d5dced9491cae99a228dbc7604474dbe3))

## [1.4.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-bare-metal-solution-v1.4.1...google-cloud-bare-metal-solution-v1.4.2) (2023-07-05)


### Bug Fixes

* Add async context manager return types ([#11444](https://github.com/googleapis/google-cloud-python/issues/11444)) ([9aa301a](https://github.com/googleapis/google-cloud-python/commit/9aa301ae6ca3080cae286a19de9cdc1b796ab37d))

## [1.4.1](https://github.com/googleapis/python-bare-metal-solution/compare/v1.4.0...v1.4.1) (2023-03-23)


### Documentation

* Fix formatting of request arg in docstring ([#91](https://github.com/googleapis/python-bare-metal-solution/issues/91)) ([88f4b1d](https://github.com/googleapis/python-bare-metal-solution/commit/88f4b1df3a35c2017d2bcdd69fa6bebaa8ff555a))

## [1.4.0](https://github.com/googleapis/python-bare-metal-solution/compare/v1.3.1...v1.4.0) (2023-03-02)


### Features

* Enable "rest" transport in Python for services supporting numeric enums ([#85](https://github.com/googleapis/python-bare-metal-solution/issues/85)) ([b371b5d](https://github.com/googleapis/python-bare-metal-solution/commit/b371b5db375c7bfecb412fbc0b369fe5d7430d83))


### Bug Fixes

* Add service_yaml parameters to `baremetalsolution_py_gapic` ([#89](https://github.com/googleapis/python-bare-metal-solution/issues/89)) ([70dd2b4](https://github.com/googleapis/python-bare-metal-solution/commit/70dd2b444a7472dcfc5e4e407cbc5b56093af68e))

## [1.3.1](https://github.com/googleapis/python-bare-metal-solution/compare/v1.3.0...v1.3.1) (2023-01-20)


### Bug Fixes

* Add context manager return types ([cef37bd](https://github.com/googleapis/python-bare-metal-solution/commit/cef37bde9035e01b310cfd75485cb2b793a2b4d9))


### Documentation

* Add documentation for enums ([cef37bd](https://github.com/googleapis/python-bare-metal-solution/commit/cef37bde9035e01b310cfd75485cb2b793a2b4d9))

## [1.3.0](https://github.com/googleapis/python-bare-metal-solution/compare/v1.2.1...v1.3.0) (2023-01-10)


### Features

* Add support for python 3.11 ([#76](https://github.com/googleapis/python-bare-metal-solution/issues/76)) ([fe74476](https://github.com/googleapis/python-bare-metal-solution/commit/fe744765a0349647e703d7fdc31e6c85e32139a3))

## [1.2.1](https://github.com/googleapis/python-bare-metal-solution/compare/v1.2.0...v1.2.1) (2022-12-08)


### Bug Fixes

* **deps:** Require google-api-core &gt;=1.34.0, >=2.11.0  ([7aeaf82](https://github.com/googleapis/python-bare-metal-solution/commit/7aeaf82e540e920055aae20c3aabcc82b866a2da))
* Drop usage of pkg_resources ([7aeaf82](https://github.com/googleapis/python-bare-metal-solution/commit/7aeaf82e540e920055aae20c3aabcc82b866a2da))
* Fix timeout default values ([7aeaf82](https://github.com/googleapis/python-bare-metal-solution/commit/7aeaf82e540e920055aae20c3aabcc82b866a2da))


### Documentation

* **samples:** Snippetgen should call await on the operation coroutine before calling result ([7aeaf82](https://github.com/googleapis/python-bare-metal-solution/commit/7aeaf82e540e920055aae20c3aabcc82b866a2da))

## [1.2.0](https://github.com/googleapis/python-bare-metal-solution/compare/v1.1.3...v1.2.0) (2022-11-16)


### Features

* add support for `google.cloud.bare_metal_solution.__version__` ([c47f1ab](https://github.com/googleapis/python-bare-metal-solution/commit/c47f1abeff25c62289752f56493cc95d5ed1aa51))
* Add typing to proto.Message based class attributes ([b20397b](https://github.com/googleapis/python-bare-metal-solution/commit/b20397bdf75aa084849c5da4d715dfcefe75eb2a))


### Bug Fixes

* Add dict typing for client_options ([c47f1ab](https://github.com/googleapis/python-bare-metal-solution/commit/c47f1abeff25c62289752f56493cc95d5ed1aa51))
* **deps:** require google-api-core &gt;=1.33.2 ([c47f1ab](https://github.com/googleapis/python-bare-metal-solution/commit/c47f1abeff25c62289752f56493cc95d5ed1aa51))


### Documentation

* **samples:** Snippetgen handling of repeated enum field ([b20397b](https://github.com/googleapis/python-bare-metal-solution/commit/b20397bdf75aa084849c5da4d715dfcefe75eb2a))

## [1.1.3](https://github.com/googleapis/python-bare-metal-solution/compare/v1.1.2...v1.1.3) (2022-10-07)


### Bug Fixes

* **deps:** Allow protobuf 3.19.5 ([#62](https://github.com/googleapis/python-bare-metal-solution/issues/62)) ([1e954d9](https://github.com/googleapis/python-bare-metal-solution/commit/1e954d9e925b69aaec45a152dd134b2911f28f3f))

## [1.1.2](https://github.com/googleapis/python-bare-metal-solution/compare/v1.1.1...v1.1.2) (2022-10-03)


### Bug Fixes

* **deps:** Require protobuf >= 3.20.2 ([#59](https://github.com/googleapis/python-bare-metal-solution/issues/59)) ([dc3b2ff](https://github.com/googleapis/python-bare-metal-solution/commit/dc3b2ff707e552b337b06509d0881e65f262bb6f))

## [1.1.1](https://github.com/googleapis/python-bare-metal-solution/compare/v1.1.0...v1.1.1) (2022-08-11)


### Bug Fixes

* **deps:** allow protobuf < 5.0.0 ([#44](https://github.com/googleapis/python-bare-metal-solution/issues/44)) ([734b40a](https://github.com/googleapis/python-bare-metal-solution/commit/734b40abaaad75f66a8b6e85ff25723bcd909a63))
* **deps:** require proto-plus >= 1.22.0 ([734b40a](https://github.com/googleapis/python-bare-metal-solution/commit/734b40abaaad75f66a8b6e85ff25723bcd909a63))

## [1.1.0](https://github.com/googleapis/python-bare-metal-solution/compare/v1.0.1...v1.1.0) (2022-07-20)


### Features

* add audience parameter ([cf60a2a](https://github.com/googleapis/python-bare-metal-solution/commit/cf60a2a1d9a70a03c62b2a57050b3574212ce688))
* add support for new API methods ([#35](https://github.com/googleapis/python-bare-metal-solution/issues/35)) ([2cfdd4d](https://github.com/googleapis/python-bare-metal-solution/commit/2cfdd4d02f3ace3ea2701584e636845f40695a7b))


### Bug Fixes

* **deps:** require google-api-core>=1.32.0,>=2.8.0 ([#37](https://github.com/googleapis/python-bare-metal-solution/issues/37)) ([cf60a2a](https://github.com/googleapis/python-bare-metal-solution/commit/cf60a2a1d9a70a03c62b2a57050b3574212ce688))
* removed Snapshots methods that were never officially released on the backend ([2cfdd4d](https://github.com/googleapis/python-bare-metal-solution/commit/2cfdd4d02f3ace3ea2701584e636845f40695a7b))
* require python 3.7+ ([#39](https://github.com/googleapis/python-bare-metal-solution/issues/39)) ([f52ab3f](https://github.com/googleapis/python-bare-metal-solution/commit/f52ab3f1a7ed08c1dbf2cb43816ff48ac31a3997))

## [1.0.1](https://github.com/googleapis/python-bare-metal-solution/compare/v1.0.0...v1.0.1) (2022-06-07)


### Bug Fixes

* **deps:** require protobuf>=3.19.0,<4.0.0 ([#29](https://github.com/googleapis/python-bare-metal-solution/issues/29)) ([c3ffc61](https://github.com/googleapis/python-bare-metal-solution/commit/c3ffc61e53b7f14a7ca15304862f5fc18e10b3df))


### Documentation

* fix changelog header to consistent size ([#27](https://github.com/googleapis/python-bare-metal-solution/issues/27)) ([15d9556](https://github.com/googleapis/python-bare-metal-solution/commit/15d95563aa6043f45dd9c064c21c5e46a1193674))

## [1.0.0](https://github.com/googleapis/python-bare-metal-solution/compare/v0.1.1...v1.0.0) (2022-04-26)


### Features

* bump release level to production/stable ([#19](https://github.com/googleapis/python-bare-metal-solution/issues/19)) ([e4bc62a](https://github.com/googleapis/python-bare-metal-solution/commit/e4bc62a66040934b659ca9bc2f85b1409ae59d25))

## [0.1.1](https://github.com/googleapis/python-bare-metal-solution/compare/v0.1.0...v0.1.1) (2022-04-21)


### Documentation

* fix type in docstring for map fields ([d7d777a](https://github.com/googleapis/python-bare-metal-solution/commit/d7d777a03e107f6bd4526253d41390f9e35dbdb2))

## 0.1.0 (2022-03-24)


### Features

* generate v2 ([5e3c652](https://github.com/googleapis/python-bare-metal-solution/commit/5e3c652e46a95ce96b295532cdc23532d0d8ae45))

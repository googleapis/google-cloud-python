# Changelog

[PyPI History][1]

[1]: https://pypi.org/project/google-cloud-storage-transfer/#history

## [1.22.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.22.0...google-cloud-storage-transfer-v1.22.1) (2026-12-26)


### Documentation

* drop redundant Supported Python Versions section from generated READMEs ([#19658](https://github.com/googleapis/google-cloud-python/issues/19658)) ([f097684](https://github.com/googleapis/google-cloud-python/commit/f09768472b8e17ba917c4f1d8f6e1ea7da36e07d))

## [1.22.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.21.0...google-cloud-storage-transfer-v1.22.0) (2026-10-01)


### Features

* declare Python3.15 support ([8775794](https://github.com/googleapis/google-cloud-python/commit/8775794508e17150023c8e7152543410014458bf))

## [1.21.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.20.0...google-cloud-storage-transfer-v1.21.0) (2026-06-02)


### Features

* regenerate google-cloud-s packages (#17086) ([40b522a8473dec7ade45113ddd44ccd960803c45](https://github.com/googleapis/google-cloud-python/commit/40b522a8473dec7ade45113ddd44ccd960803c45))

## [1.20.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.19.0...google-cloud-storage-transfer-v1.20.0) (2026-03-26)


### Features

* Allow Protobuf 7.x ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* update image to us-central1-docker.pkg.dev/cloud-sdk-librarian-prod/images-prod/python-librarian-generator@sha256:f5426423676c75008c2135037e7b98f78cbb99f78b3c46fe043b6897be92d836 ([3654fe76d755dd8db62ece81d5770ec58b3624df](https://github.com/googleapis/google-cloud-python/commit/3654fe76d755dd8db62ece81d5770ec58b3624df))


### Bug Fixes

* Require Python 3.9 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Require google-api-core >= 2.11.0 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Improve type checking ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))

## [1.19.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.18.0...google-cloud-storage-transfer-v1.19.0) (2026-01-09)


### Features

* auto-enable mTLS when supported certificates are detected ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))
* check Python and dependency versions in generated GAPICs ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))

## [1.18.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.17.0...google-cloud-storage-transfer-v1.18.0) (2025-10-20)


### Features

* Add support for Python 3.14  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))


### Bug Fixes

* Deprecate credentials_file argument  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))

## [1.17.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.16.1...google-cloud-storage-transfer-v1.17.0) (2025-05-26)


### Features

* support Azure federated identity ([4b52aac](https://github.com/googleapis/google-cloud-python/commit/4b52aacb8dbc12467dcdb76de47d522ba1d55d6d))
* support BYOSA ([4b52aac](https://github.com/googleapis/google-cloud-python/commit/4b52aacb8dbc12467dcdb76de47d522ba1d55d6d))


### Documentation

* A comment for enum value `COPY` in enum `LoggableAction` is changed ([4b52aac](https://github.com/googleapis/google-cloud-python/commit/4b52aacb8dbc12467dcdb76de47d522ba1d55d6d))
* A comment for field `end_time_of_day` in message `.google.storagetransfer.v1.Schedule` is changed ([4b52aac](https://github.com/googleapis/google-cloud-python/commit/4b52aacb8dbc12467dcdb76de47d522ba1d55d6d))
* A comment for field `list_url` in message `.google.storagetransfer.v1.HttpData` is changed ([4b52aac](https://github.com/googleapis/google-cloud-python/commit/4b52aacb8dbc12467dcdb76de47d522ba1d55d6d))
* A comment for field `overwrite_objects_already_existing_in_sink` in message `.google.storagetransfer.v1.TransferOptions` is changed ([4b52aac](https://github.com/googleapis/google-cloud-python/commit/4b52aacb8dbc12467dcdb76de47d522ba1d55d6d))
* A comment for message `ObjectConditions` is changed ([4b52aac](https://github.com/googleapis/google-cloud-python/commit/4b52aacb8dbc12467dcdb76de47d522ba1d55d6d))

## [1.16.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.16.0...google-cloud-storage-transfer-v1.16.1) (2025-03-15)


### Bug Fixes

* [Many APIs] Allow Protobuf 6.x ([784a3ca](https://github.com/googleapis/google-cloud-python/commit/784a3ca7a180453320521753f5bce71de329d65c))
* remove setup.cfg configuration for creating universal wheels ([#13659](https://github.com/googleapis/google-cloud-python/issues/13659)) ([59bfd42](https://github.com/googleapis/google-cloud-python/commit/59bfd42cf8a2eaeed696a7504890bce5aae815ce))

## [1.16.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.15.0...google-cloud-storage-transfer-v1.16.0) (2025-02-12)


### Features

* Add REST Interceptors which support reading metadata ([87b5382](https://github.com/googleapis/google-cloud-python/commit/87b5382a05b7a0c9faeabaf3e2baa6f05c88bb8e))
* Add support for reading selective GAPIC generation methods from service YAML ([87b5382](https://github.com/googleapis/google-cloud-python/commit/87b5382a05b7a0c9faeabaf3e2baa6f05c88bb8e))

## [1.15.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.14.0...google-cloud-storage-transfer-v1.15.0) (2024-12-18)


### Features

* [google-cloud-storage-transfer] support cross-bucket replication ([#13372](https://github.com/googleapis/google-cloud-python/issues/13372)) ([20d6e4c](https://github.com/googleapis/google-cloud-python/commit/20d6e4ca97d18e711abde3cda6953b8476ad489f))

## [1.14.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.13.1...google-cloud-storage-transfer-v1.14.0) (2024-12-12)


### Features

* Add support for opt-in debug logging ([856e0f0](https://github.com/googleapis/google-cloud-python/commit/856e0f07bd5212d60ad64be4c16ac8fafd07850b))


### Bug Fixes

* Fix typing issue with gRPC metadata when key ends in -bin ([856e0f0](https://github.com/googleapis/google-cloud-python/commit/856e0f07bd5212d60ad64be4c16ac8fafd07850b))

## [1.13.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.13.0...google-cloud-storage-transfer-v1.13.1) (2024-11-11)


### Bug Fixes

* disable universe-domain validation  ([#13246](https://github.com/googleapis/google-cloud-python/issues/13246)) ([bcad563](https://github.com/googleapis/google-cloud-python/commit/bcad563acea541bb51f9fbd005f18e9f32e381f0))

## [1.13.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.12.0...google-cloud-storage-transfer-v1.13.0) (2024-10-24)


### Features

* Add support for Python 3.13 ([#13210](https://github.com/googleapis/google-cloud-python/issues/13210)) ([0b62ac6](https://github.com/googleapis/google-cloud-python/commit/0b62ac6aa99bd3259a088097630f2bd1f06825e6))

## [1.12.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.11.5...google-cloud-storage-transfer-v1.12.0) (2024-08-19)


### Features

* add GCS Managed Folders ([9c54c1d](https://github.com/googleapis/google-cloud-python/commit/9c54c1d92e54f71f35d8e7a65bb16f730ec841b0))
* add HDFS configuration ([9c54c1d](https://github.com/googleapis/google-cloud-python/commit/9c54c1d92e54f71f35d8e7a65bb16f730ec841b0))
* add S3 Cloudfront Domain ([9c54c1d](https://github.com/googleapis/google-cloud-python/commit/9c54c1d92e54f71f35d8e7a65bb16f730ec841b0))
* add S3 Managed Private Network ([9c54c1d](https://github.com/googleapis/google-cloud-python/commit/9c54c1d92e54f71f35d8e7a65bb16f730ec841b0))

## [1.11.5](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.11.4...google-cloud-storage-transfer-v1.11.5) (2024-07-30)


### Bug Fixes

* Retry and timeout values do not propagate in requests during pagination ([9cdac77](https://github.com/googleapis/google-cloud-python/commit/9cdac77b20a8c9720aa668639e3ca6d1e759a2de))

## [1.11.4](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.11.3...google-cloud-storage-transfer-v1.11.4) (2024-07-08)


### Bug Fixes

* Allow Protobuf 5.x ([#12870](https://github.com/googleapis/google-cloud-python/issues/12870)) ([4d16761](https://github.com/googleapis/google-cloud-python/commit/4d16761640dd8e35410b3219b7d675d7668d2f88))

## [1.11.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.11.2...google-cloud-storage-transfer-v1.11.3) (2024-03-05)


### Bug Fixes

* **deps:** Exclude google-auth 2.24.0 and 2.25.0 ([#12387](https://github.com/googleapis/google-cloud-python/issues/12387)) ([12ce658](https://github.com/googleapis/google-cloud-python/commit/12ce658210f148eb93d9ff501568fb6f88e77f18))

## [1.11.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.11.1...google-cloud-storage-transfer-v1.11.2) (2024-02-22)


### Bug Fixes

* **deps:** [Many APIs] Require `google-api-core&gt;=1.34.1` ([#12309](https://github.com/googleapis/google-cloud-python/issues/12309)) ([c23398a](https://github.com/googleapis/google-cloud-python/commit/c23398a48d23d48e7f96971dd504ff184841666b))
* fix ValueError in test__validate_universe_domain ([2451e88](https://github.com/googleapis/google-cloud-python/commit/2451e88f302bc582b3f6d01a6ec6aceba7646252))

## [1.11.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.11.0...google-cloud-storage-transfer-v1.11.1) (2024-02-06)


### Bug Fixes

* Add google-auth as a direct dependency ([9e8d039](https://github.com/googleapis/google-cloud-python/commit/9e8d0399c488cb5125d3144ad4a8e25794c123fb))
* Add staticmethod decorator to `_get_client_cert_source` and `_get_api_endpoint` ([9e8d039](https://github.com/googleapis/google-cloud-python/commit/9e8d0399c488cb5125d3144ad4a8e25794c123fb))
* Resolve AttributeError 'Credentials' object has no attribute 'universe_domain' ([9e8d039](https://github.com/googleapis/google-cloud-python/commit/9e8d0399c488cb5125d3144ad4a8e25794c123fb))

## [1.11.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.10.0...google-cloud-storage-transfer-v1.11.0) (2024-02-01)


### Features

* Allow users to explicitly configure universe domain ([#12243](https://github.com/googleapis/google-cloud-python/issues/12243)) ([e14d4b1](https://github.com/googleapis/google-cloud-python/commit/e14d4b13a883876a420c498a044dc34ea5122629))

## [1.10.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-storage-transfer-v1.9.2...google-cloud-storage-transfer-v1.10.0) (2023-12-07)


### Features

* Add support for python 3.12 ([e9655df](https://github.com/googleapis/google-cloud-python/commit/e9655dff9f393bf3382c668ea2a31dd3332ed192))
* Introduce compatibility with native namespace packages ([e9655df](https://github.com/googleapis/google-cloud-python/commit/e9655dff9f393bf3382c668ea2a31dd3332ed192))


### Bug Fixes

* Require proto-plus &gt;= 1.22.3 ([e9655df](https://github.com/googleapis/google-cloud-python/commit/e9655dff9f393bf3382c668ea2a31dd3332ed192))
* Use `retry_async` instead of `retry` in async client ([e9655df](https://github.com/googleapis/google-cloud-python/commit/e9655dff9f393bf3382c668ea2a31dd3332ed192))

## [1.9.2](https://github.com/googleapis/python-storage-transfer/compare/v1.9.1...v1.9.2) (2023-09-13)


### Documentation

* Minor formatting ([b9b8298](https://github.com/googleapis/python-storage-transfer/commit/b9b8298970fa1277369900a2de7e27ea31d52196))

## [1.9.1](https://github.com/googleapis/python-storage-transfer/compare/v1.9.0...v1.9.1) (2023-07-04)


### Bug Fixes

* Add async context manager return types ([#163](https://github.com/googleapis/python-storage-transfer/issues/163)) ([b1d5f2f](https://github.com/googleapis/python-storage-transfer/commit/b1d5f2f9958b18d705277e521aea1c48674d57dd))

## [1.9.0](https://github.com/googleapis/python-storage-transfer/compare/v1.8.1...v1.9.0) (2023-06-28)


### Features

* Add event driven transfer configuration ([#159](https://github.com/googleapis/python-storage-transfer/issues/159)) ([9091a10](https://github.com/googleapis/python-storage-transfer/commit/9091a1009975ef0234325eea7f81a7f313ddd2f2))

## [1.8.1](https://github.com/googleapis/python-storage-transfer/compare/v1.8.0...v1.8.1) (2023-03-23)


### Documentation

* Fix formatting of request arg in docstring ([#151](https://github.com/googleapis/python-storage-transfer/issues/151)) ([8af4265](https://github.com/googleapis/python-storage-transfer/commit/8af4265865eadabd21957fc9efb375d5ca3ac1a6))

## [1.8.0](https://github.com/googleapis/python-storage-transfer/compare/v1.7.1...v1.8.0) (2023-02-28)


### Features

* Enable "rest" transport in Python for services supporting numeric enums ([20ec491](https://github.com/googleapis/python-storage-transfer/commit/20ec49112218b78212bf8b20437f3e63da2fb86e))

## [1.7.1](https://github.com/googleapis/python-storage-transfer/compare/v1.7.0...v1.7.1) (2023-01-20)


### Bug Fixes

* Add context manager return types ([9d82949](https://github.com/googleapis/python-storage-transfer/commit/9d829491f92ad177fd93e121a04bc4afe28ebe87))


### Documentation

* Add documentation for enums ([9d82949](https://github.com/googleapis/python-storage-transfer/commit/9d829491f92ad177fd93e121a04bc4afe28ebe87))

## [1.7.0](https://github.com/googleapis/python-storage-transfer/compare/v1.6.0...v1.7.0) (2023-01-10)


### Features

* Add support for python 3.11 ([#139](https://github.com/googleapis/python-storage-transfer/issues/139)) ([d561a86](https://github.com/googleapis/python-storage-transfer/commit/d561a865a400f1c6b5ebf1b76d603eb5d3e2e8de))

## [1.6.0](https://github.com/googleapis/python-storage-transfer/compare/v1.5.2...v1.6.0) (2022-12-15)


### Features

* Add support for `google.cloud.storage_transfer.__version__` ([d1754b0](https://github.com/googleapis/python-storage-transfer/commit/d1754b074c896e1704c68e060999994ac98b34e6))
* Add typing to proto.Message based class attributes ([d1754b0](https://github.com/googleapis/python-storage-transfer/commit/d1754b074c896e1704c68e060999994ac98b34e6))


### Bug Fixes

* Add dict typing for client_options ([d1754b0](https://github.com/googleapis/python-storage-transfer/commit/d1754b074c896e1704c68e060999994ac98b34e6))
* **deps:** Require google-api-core &gt;=1.34.0, >=2.11.0  ([a7aabc5](https://github.com/googleapis/python-storage-transfer/commit/a7aabc53128d85c5c25910e0dd95a31c12c67387))
* Drop usage of pkg_resources ([a7aabc5](https://github.com/googleapis/python-storage-transfer/commit/a7aabc53128d85c5c25910e0dd95a31c12c67387))
* Fix timeout default values ([a7aabc5](https://github.com/googleapis/python-storage-transfer/commit/a7aabc53128d85c5c25910e0dd95a31c12c67387))


### Documentation

* **samples:** Snippetgen handling of repeated enum field ([d1754b0](https://github.com/googleapis/python-storage-transfer/commit/d1754b074c896e1704c68e060999994ac98b34e6))
* **samples:** Snippetgen should call await on the operation coroutine before calling result ([a7aabc5](https://github.com/googleapis/python-storage-transfer/commit/a7aabc53128d85c5c25910e0dd95a31c12c67387))

## [1.5.2](https://github.com/googleapis/python-storage-transfer/compare/v1.5.1...v1.5.2) (2022-10-07)


### Bug Fixes

* **deps:** Allow protobuf 3.19.5 ([#128](https://github.com/googleapis/python-storage-transfer/issues/128)) ([97af8c4](https://github.com/googleapis/python-storage-transfer/commit/97af8c4ebbde3e90c1dd8d7674f91ee55240b575))

## [1.5.1](https://github.com/googleapis/python-storage-transfer/compare/v1.5.0...v1.5.1) (2022-09-29)


### Bug Fixes

* **deps:** Require protobuf >= 3.20.2 ([#126](https://github.com/googleapis/python-storage-transfer/issues/126)) ([97051d1](https://github.com/googleapis/python-storage-transfer/commit/97051d16a7df38782074ef079bdf81da36f2e32b))

## [1.5.0](https://github.com/googleapis/python-storage-transfer/compare/v1.4.1...v1.5.0) (2022-09-12)


### Features

* add AWS S3 compatible data source ([7bbaafb](https://github.com/googleapis/python-storage-transfer/commit/7bbaafb7a3b16aef6993656a8e49e4a35db9a479))
* Add default retry configuration ([#123](https://github.com/googleapis/python-storage-transfer/issues/123)) ([7bbaafb](https://github.com/googleapis/python-storage-transfer/commit/7bbaafb7a3b16aef6993656a8e49e4a35db9a479))
* add DeleteTransferJob operation ([7bbaafb](https://github.com/googleapis/python-storage-transfer/commit/7bbaafb7a3b16aef6993656a8e49e4a35db9a479))

## [1.4.1](https://github.com/googleapis/python-storage-transfer/compare/v1.4.0...v1.4.1) (2022-08-11)


### Bug Fixes

* **deps:** allow protobuf < 5.0.0 ([#111](https://github.com/googleapis/python-storage-transfer/issues/111)) ([b0b5273](https://github.com/googleapis/python-storage-transfer/commit/b0b5273cb9efecc67ea3d447e6183d96ca5fdb9d))
* **deps:** require proto-plus >= 1.22.0 ([b0b5273](https://github.com/googleapis/python-storage-transfer/commit/b0b5273cb9efecc67ea3d447e6183d96ca5fdb9d))

## [1.4.0](https://github.com/googleapis/python-storage-transfer/compare/v1.3.1...v1.4.0) (2022-07-16)


### Features

* add audience parameter ([43557a9](https://github.com/googleapis/python-storage-transfer/commit/43557a91c4859419faf8b58dc99b4029c9e4af82))


### Bug Fixes

* **deps:** require google-api-core>=1.32.0,>=2.8.0 ([#105](https://github.com/googleapis/python-storage-transfer/issues/105)) ([4143850](https://github.com/googleapis/python-storage-transfer/commit/4143850ba16819079263be6067f164be81b56aa9))
* require python 3.7+ ([#103](https://github.com/googleapis/python-storage-transfer/issues/103)) ([3d6833b](https://github.com/googleapis/python-storage-transfer/commit/3d6833b82979ff3f19b6a69807a596f82864dbe8))

## [1.3.1](https://github.com/googleapis/python-storage-transfer/compare/v1.3.0...v1.3.1) (2022-06-03)


### Bug Fixes

* **deps:** require protobuf <4.0.0dev ([#93](https://github.com/googleapis/python-storage-transfer/issues/93)) ([1e288aa](https://github.com/googleapis/python-storage-transfer/commit/1e288aa89ce3956d62c8cc111048d2f5fd2dc333))


### Documentation

* fix changelog header to consistent size ([#94](https://github.com/googleapis/python-storage-transfer/issues/94)) ([166df9d](https://github.com/googleapis/python-storage-transfer/commit/166df9d118ee5539c2fae22f191b5bf5ae2c9e3e))

## [1.3.0](https://github.com/googleapis/python-storage-transfer/compare/v1.2.1...v1.3.0) (2022-04-14)


### Features

* add support for Agent Pools ([#74](https://github.com/googleapis/python-storage-transfer/issues/74)) ([131bef4](https://github.com/googleapis/python-storage-transfer/commit/131bef48fa04b6b3b483675f0f07fc819a6f20d6))
* add support for Cloud Logging ([131bef4](https://github.com/googleapis/python-storage-transfer/commit/131bef48fa04b6b3b483675f0f07fc819a6f20d6))
* add support for metadata preservation ([131bef4](https://github.com/googleapis/python-storage-transfer/commit/131bef48fa04b6b3b483675f0f07fc819a6f20d6))
* add support for transferring a specific list of objects (manifest) ([131bef4](https://github.com/googleapis/python-storage-transfer/commit/131bef48fa04b6b3b483675f0f07fc819a6f20d6))
* add support for transfers between file systems ([131bef4](https://github.com/googleapis/python-storage-transfer/commit/131bef48fa04b6b3b483675f0f07fc819a6f20d6))

## [1.2.1](https://github.com/googleapis/python-storage-transfer/compare/v1.2.0...v1.2.1) (2022-03-05)


### Bug Fixes

* **deps:** require google-api-core>=1.31.5, >=2.3.2 ([#65](https://github.com/googleapis/python-storage-transfer/issues/65)) ([346af01](https://github.com/googleapis/python-storage-transfer/commit/346af014507c865762df837ef55c15e16e804dd7))

## [1.2.0](https://github.com/googleapis/python-storage-transfer/compare/v1.1.1...v1.2.0) (2022-02-26)


### Features

* add api key support ([#52](https://github.com/googleapis/python-storage-transfer/issues/52)) ([156018b](https://github.com/googleapis/python-storage-transfer/commit/156018bebebd48b7755bda1edf04503277ea698c))


### Bug Fixes

* resolve DuplicateCredentialArgs error when using credentials_file ([a4047a2](https://github.com/googleapis/python-storage-transfer/commit/a4047a2365a528be06b98c0ac378138796e78289))


### Documentation

* add generated snippets ([#60](https://github.com/googleapis/python-storage-transfer/issues/60)) ([68c14e6](https://github.com/googleapis/python-storage-transfer/commit/68c14e6783eb51ba0820ba73757afd61b17ce16c))

## [1.1.1](https://www.github.com/googleapis/python-storage-transfer/compare/v1.1.0...v1.1.1) (2021-11-01)


### Bug Fixes

* **deps:** drop packaging dependency ([4ab0dba](https://www.github.com/googleapis/python-storage-transfer/commit/4ab0dba044184036c40020443384f0966fee21c5))
* **deps:** require google-api-core >= 1.28.0 ([4ab0dba](https://www.github.com/googleapis/python-storage-transfer/commit/4ab0dba044184036c40020443384f0966fee21c5))


### Documentation

* list oneofs in docstring ([4ab0dba](https://www.github.com/googleapis/python-storage-transfer/commit/4ab0dba044184036c40020443384f0966fee21c5))

## [1.1.0](https://www.github.com/googleapis/python-storage-transfer/compare/v1.0.2...v1.1.0) (2021-10-15)


### Features

* add context manager support in client ([#28](https://www.github.com/googleapis/python-storage-transfer/issues/28)) ([54fcd0f](https://www.github.com/googleapis/python-storage-transfer/commit/54fcd0f6c21f85f140136a3a73e74184bb88c249))
* add support for python 3.10 ([#32](https://www.github.com/googleapis/python-storage-transfer/issues/32)) ([bd43b0a](https://www.github.com/googleapis/python-storage-transfer/commit/bd43b0a8f16ad532686d8a0fef80d231896b315f))

## [1.0.2](https://www.github.com/googleapis/python-storage-transfer/compare/v1.0.1...v1.0.2) (2021-09-30)


### Bug Fixes

* improper types in pagers generation ([fa6382c](https://www.github.com/googleapis/python-storage-transfer/commit/fa6382c6d2e82faa0a8e75993c03f5e4b0fdeb6c))

## [1.0.1](https://www.github.com/googleapis/python-storage-transfer/compare/v1.0.0...v1.0.1) (2021-09-24)


### Bug Fixes

* add 'dict' annotation type to 'request' ([aef02f1](https://www.github.com/googleapis/python-storage-transfer/commit/aef02f19b0bf968aec171a8d61cb9066e2d53b00))

## [1.0.0](https://www.github.com/googleapis/python-storage-transfer/compare/v0.1.0...v1.0.0) (2021-08-31)


### Features

* bump release level to production/stable ([#6](https://www.github.com/googleapis/python-storage-transfer/issues/6)) ([2c68696](https://www.github.com/googleapis/python-storage-transfer/commit/2c686965213a416bfc42030e73fa340213e1dd70))

## 0.1.0 (2021-07-30)


### Features

* generate v1 ([c293e10](https://www.github.com/googleapis/python-storage-transfer/commit/c293e10a9dc5eefc8b4f90d743767d8caf3e6d62))


### Miscellaneous Chores

* release as 0.1.0 ([#1](https://www.github.com/googleapis/python-storage-transfer/issues/1)) ([eab6d8c](https://www.github.com/googleapis/python-storage-transfer/commit/eab6d8c030d68bd657d3cee9865fafa3ab2b5f42))

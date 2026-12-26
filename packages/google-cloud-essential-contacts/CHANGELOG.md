# Changelog

[PyPI History][1]

[1]: https://pypi.org/project/google-cloud-essential-contacts/#history

## [1.15.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.15.0...google-cloud-essential-contacts-v1.15.1) (2026-12-26)


### Documentation

* drop redundant Supported Python Versions section from generated READMEs ([#19658](https://github.com/googleapis/google-cloud-python/issues/19658)) ([f097684](https://github.com/googleapis/google-cloud-python/commit/f09768472b8e17ba917c4f1d8f6e1ea7da36e07d))

## [1.15.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.14.0...google-cloud-essential-contacts-v1.15.0) (2026-10-01)


### Features

* declare Python3.15 support ([8775794](https://github.com/googleapis/google-cloud-python/commit/8775794508e17150023c8e7152543410014458bf))

## [1.14.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.13.0...google-cloud-essential-contacts-v1.14.0) (2026-06-22)


### Features

* regenerate google-cloud-[e-i] packages ([#17079](https://github.com/googleapis/google-cloud-python/issues/17079)) ([5239b18](https://github.com/googleapis/google-cloud-python/commit/5239b1814f216676bf02dea08726313ad355439d))

## [1.13.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.12.0...google-cloud-essential-contacts-v1.13.0) (2026-03-26)


### Features

* Allow Protobuf 7.x ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* update image to us-central1-docker.pkg.dev/cloud-sdk-librarian-prod/images-prod/python-librarian-generator@sha256:f5426423676c75008c2135037e7b98f78cbb99f78b3c46fe043b6897be92d836 ([3654fe76d755dd8db62ece81d5770ec58b3624df](https://github.com/googleapis/google-cloud-python/commit/3654fe76d755dd8db62ece81d5770ec58b3624df))


### Bug Fixes

* Require Python 3.9 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Require google-api-core >= 2.11.0 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Improve type checking ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))

## [1.12.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.11.0...google-cloud-essential-contacts-v1.12.0) (2026-01-08)


### Features

* auto-enable mTLS when supported certificates are detected ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))
* check Python and dependency versions in generated GAPICs ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))

## [1.11.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.10.2...google-cloud-essential-contacts-v1.11.0) (2025-10-16)


### Features

* Add support for Python 3.14  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))


### Bug Fixes

* Deprecate credentials_file argument  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))

## [1.10.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.10.1...google-cloud-essential-contacts-v1.10.2) (2025-06-11)


### Documentation

* Update import statement example in README ([821bdb1](https://github.com/googleapis/google-cloud-python/commit/821bdb1d108c8e77a7a576557aa95d4b9c943e12))

## [1.10.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.10.0...google-cloud-essential-contacts-v1.10.1) (2025-03-15)


### Bug Fixes

* [Many APIs] Allow Protobuf 6.x ([e06ee32](https://github.com/googleapis/google-cloud-python/commit/e06ee325de4125cdfcaf040a77dc9ccc82843260))
* remove setup.cfg configuration for creating universal wheels ([#13659](https://github.com/googleapis/google-cloud-python/issues/13659)) ([59bfd42](https://github.com/googleapis/google-cloud-python/commit/59bfd42cf8a2eaeed696a7504890bce5aae815ce))

## [1.10.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.9.0...google-cloud-essential-contacts-v1.10.0) (2025-02-12)


### Features

* Add REST Interceptors which support reading metadata ([908d742](https://github.com/googleapis/google-cloud-python/commit/908d7421a4adadd7407df7ec2a25e25688ff180f))
* Add support for reading selective GAPIC generation methods from service YAML ([908d742](https://github.com/googleapis/google-cloud-python/commit/908d7421a4adadd7407df7ec2a25e25688ff180f))

## [1.9.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.8.1...google-cloud-essential-contacts-v1.9.0) (2024-12-12)


### Features

* Add support for opt-in debug logging ([819e8fb](https://github.com/googleapis/google-cloud-python/commit/819e8fb3159c39f6c8eb6d7c0b75927134d6ceb2))


### Bug Fixes

* Fix typing issue with gRPC metadata when key ends in -bin ([819e8fb](https://github.com/googleapis/google-cloud-python/commit/819e8fb3159c39f6c8eb6d7c0b75927134d6ceb2))

## [1.8.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.8.0...google-cloud-essential-contacts-v1.8.1) (2024-11-11)


### Bug Fixes

* disable universe-domain validation ([#13242](https://github.com/googleapis/google-cloud-python/issues/13242)) ([b479ff8](https://github.com/googleapis/google-cloud-python/commit/b479ff841ed93a18393a188ee1d72edf9fb729ec))

## [1.8.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.7.6...google-cloud-essential-contacts-v1.8.0) (2024-10-24)


### Features

* Add support for Python 3.13 ([#13206](https://github.com/googleapis/google-cloud-python/issues/13206)) ([eb980d5](https://github.com/googleapis/google-cloud-python/commit/eb980d55b2d01d776fa94c3ce408a11f6d366c8a))

## [1.7.6](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.7.5...google-cloud-essential-contacts-v1.7.6) (2024-10-23)


### Documentation

* [google-cloud-essential-contacts] Marks the `google.cloud.essentialcontacts.v1.Contact.validation_state` field as `output_only` ([#13165](https://github.com/googleapis/google-cloud-python/issues/13165)) ([20472b8](https://github.com/googleapis/google-cloud-python/commit/20472b8af555f8fb778072237b2c7723f4df46e5))

## [1.7.5](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.7.4...google-cloud-essential-contacts-v1.7.5) (2024-07-30)


### Bug Fixes

* Retry and timeout values do not propagate in requests during pagination ([189922a](https://github.com/googleapis/google-cloud-python/commit/189922a0fbe969dedc7b0f78a62ccb2e5d3f29a9))

## [1.7.4](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.7.3...google-cloud-essential-contacts-v1.7.4) (2024-07-08)


### Bug Fixes

* Allow Protobuf 5.x ([#12866](https://github.com/googleapis/google-cloud-python/issues/12866)) ([40e1810](https://github.com/googleapis/google-cloud-python/commit/40e18101eaaeefe4baa090c3b4f7a96209ea5735))

## [1.7.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.7.2...google-cloud-essential-contacts-v1.7.3) (2024-03-05)


### Bug Fixes

* **deps:** Exclude google-auth 2.24.0 and 2.25.0 ([#12384](https://github.com/googleapis/google-cloud-python/issues/12384)) ([c69966f](https://github.com/googleapis/google-cloud-python/commit/c69966fa7aac2cba4e22513e4a053b3754f8ea5e))

## [1.7.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.7.1...google-cloud-essential-contacts-v1.7.2) (2024-02-22)


### Bug Fixes

* [Many APIs] fix `ValueError` in `test__validate_universe_domain` ([#12283](https://github.com/googleapis/google-cloud-python/issues/12283)) ([f20b41a](https://github.com/googleapis/google-cloud-python/commit/f20b41ac35b02a40135b83edfe819ff7a355ab21))
* **deps:** [Many APIs] Require `google-api-core&gt;=1.34.1` ([#12306](https://github.com/googleapis/google-cloud-python/issues/12306)) ([1e787f2](https://github.com/googleapis/google-cloud-python/commit/1e787f2079ac41ce634c7b90f02a6597cecb64be))

## [1.7.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.7.0...google-cloud-essential-contacts-v1.7.1) (2024-02-06)


### Bug Fixes

* Add google-auth as a direct dependency ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))
* Add staticmethod decorator to _get_client_cert_source and _get_api_endpoint ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))
* Resolve AttributeError 'Credentials' object has no attribute 'universe_domain' ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))

## [1.7.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.6.0...google-cloud-essential-contacts-v1.7.0) (2024-02-01)


### Features

* Allow users to explicitly configure universe domain ([#12240](https://github.com/googleapis/google-cloud-python/issues/12240)) ([d51f832](https://github.com/googleapis/google-cloud-python/commit/d51f83298f89dbae23af1a146411b296eba6bba2))

## [1.6.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.5.4...google-cloud-essential-contacts-v1.6.0) (2023-12-07)


### Features

* Add support for python 3.12 ([fb6f9db](https://github.com/googleapis/google-cloud-python/commit/fb6f9dbfadfe1a8ca3b236e0cae5c85cf2862f3e))
* Introduce compatibility with native namespace packages ([fb6f9db](https://github.com/googleapis/google-cloud-python/commit/fb6f9dbfadfe1a8ca3b236e0cae5c85cf2862f3e))


### Bug Fixes

* Require proto-plus &gt;= 1.22.3 ([fb6f9db](https://github.com/googleapis/google-cloud-python/commit/fb6f9dbfadfe1a8ca3b236e0cae5c85cf2862f3e))
* Use `retry_async` instead of `retry` in async client ([fb6f9db](https://github.com/googleapis/google-cloud-python/commit/fb6f9dbfadfe1a8ca3b236e0cae5c85cf2862f3e))

## [1.5.4](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.5.3...google-cloud-essential-contacts-v1.5.4) (2023-09-19)


### Documentation

* Minor formatting ([#11632](https://github.com/googleapis/google-cloud-python/issues/11632)) ([dbee08f](https://github.com/googleapis/google-cloud-python/commit/dbee08f2df63e1906ba13b0d3060eec5a80c79e2))

## [1.5.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.5.2...google-cloud-essential-contacts-v1.5.3) (2023-07-05)


### Bug Fixes

* Add async context manager return types ([#11446](https://github.com/googleapis/google-cloud-python/issues/11446)) ([37682b7](https://github.com/googleapis/google-cloud-python/commit/37682b7793cfe0dcb27963fea7e474b3b85571c9))

## [1.5.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-essential-contacts-v1.5.1...google-cloud-essential-contacts-v1.5.2) (2023-06-22)


### Documentation

* mark fields in Contacts message as REQUIRED ([#11420](https://github.com/googleapis/google-cloud-python/issues/11420)) ([a83db2d](https://github.com/googleapis/google-cloud-python/commit/a83db2d4927470f22ccf82a8bcbb40d4e3b061f7))

## [1.5.1](https://github.com/googleapis/python-essential-contacts/compare/v1.5.0...v1.5.1) (2023-03-23)


### Documentation

* Fix formatting of request arg in docstring ([#174](https://github.com/googleapis/python-essential-contacts/issues/174)) ([a2b2648](https://github.com/googleapis/python-essential-contacts/commit/a2b26489c3e78b8861ce7c81598e723722925780))

## [1.5.0](https://github.com/googleapis/python-essential-contacts/compare/v1.4.1...v1.5.0) (2023-02-09)


### Features

* Enable "rest" transport in Python for services supporting numeric enums ([#167](https://github.com/googleapis/python-essential-contacts/issues/167)) ([d9a0a35](https://github.com/googleapis/python-essential-contacts/commit/d9a0a3569ffab694648e4357cd99e303dc562b8f))

## [1.4.1](https://github.com/googleapis/python-essential-contacts/compare/v1.4.0...v1.4.1) (2023-01-20)


### Bug Fixes

* Add context manager return types ([a7d37c6](https://github.com/googleapis/python-essential-contacts/commit/a7d37c62b7dca7e06074e32135883aebfa8cb67a))


### Documentation

* Add documentation for enums ([a7d37c6](https://github.com/googleapis/python-essential-contacts/commit/a7d37c62b7dca7e06074e32135883aebfa8cb67a))

## [1.4.0](https://github.com/googleapis/python-essential-contacts/compare/v1.3.0...v1.4.0) (2023-01-10)


### Features

* Add support for python 3.11 ([#159](https://github.com/googleapis/python-essential-contacts/issues/159)) ([8dabf04](https://github.com/googleapis/python-essential-contacts/commit/8dabf04c65d5791d032c8ddffcc9513c1826cabe))

## [1.3.0](https://github.com/googleapis/python-essential-contacts/compare/v1.2.3...v1.3.0) (2022-12-15)


### Features

* Add support for `google.cloud.essential_contacts.__version__` ([c0944f7](https://github.com/googleapis/python-essential-contacts/commit/c0944f7dcaf602caec054993037579465c88a97f))
* Add typing to proto.Message based class attributes ([c0944f7](https://github.com/googleapis/python-essential-contacts/commit/c0944f7dcaf602caec054993037579465c88a97f))


### Bug Fixes

* Add dict typing for client_options ([c0944f7](https://github.com/googleapis/python-essential-contacts/commit/c0944f7dcaf602caec054993037579465c88a97f))
* **deps:** Require google-api-core &gt;=1.34.0, >=2.11.0  ([6db782b](https://github.com/googleapis/python-essential-contacts/commit/6db782b46285fee632b227e4870c426e9b39e38d))
* Drop usage of pkg_resources ([6db782b](https://github.com/googleapis/python-essential-contacts/commit/6db782b46285fee632b227e4870c426e9b39e38d))
* Fix timeout default values ([6db782b](https://github.com/googleapis/python-essential-contacts/commit/6db782b46285fee632b227e4870c426e9b39e38d))


### Documentation

* **samples:** Snippetgen handling of repeated enum field ([c0944f7](https://github.com/googleapis/python-essential-contacts/commit/c0944f7dcaf602caec054993037579465c88a97f))
* **samples:** Snippetgen should call await on the operation coroutine before calling result ([6db782b](https://github.com/googleapis/python-essential-contacts/commit/6db782b46285fee632b227e4870c426e9b39e38d))

## [1.2.3](https://github.com/googleapis/python-essential-contacts/compare/v1.2.2...v1.2.3) (2022-10-07)


### Bug Fixes

* **deps:** Allow protobuf 3.19.5 ([#149](https://github.com/googleapis/python-essential-contacts/issues/149)) ([08c8e3d](https://github.com/googleapis/python-essential-contacts/commit/08c8e3d74e7da9ed800c7941c387a6ba79149cf6))

## [1.2.2](https://github.com/googleapis/python-essential-contacts/compare/v1.2.1...v1.2.2) (2022-10-03)


### Bug Fixes

* **deps:** Require protobuf >= 3.20.2 ([#147](https://github.com/googleapis/python-essential-contacts/issues/147)) ([6ae6295](https://github.com/googleapis/python-essential-contacts/commit/6ae6295cf57bff2ee6c1a5c48173bee7bf8cc446))

## [1.2.1](https://github.com/googleapis/python-essential-contacts/compare/v1.2.0...v1.2.1) (2022-08-11)


### Bug Fixes

* **deps:** allow protobuf < 5.0.0 ([#134](https://github.com/googleapis/python-essential-contacts/issues/134)) ([36bc3d8](https://github.com/googleapis/python-essential-contacts/commit/36bc3d8de260870491bb2b8113576d9f6f73575d))
* **deps:** require proto-plus >= 1.22.0 ([36bc3d8](https://github.com/googleapis/python-essential-contacts/commit/36bc3d8de260870491bb2b8113576d9f6f73575d))

## [1.2.0](https://github.com/googleapis/python-essential-contacts/compare/v1.1.2...v1.2.0) (2022-07-14)


### Features

* add audience parameter ([f5ffbce](https://github.com/googleapis/python-essential-contacts/commit/f5ffbce9df326bb39a343f242d14e47f47895c4c))


### Bug Fixes

* **deps:** require google-api-core>=1.32.0,>=2.8.0 ([#126](https://github.com/googleapis/python-essential-contacts/issues/126)) ([f5ffbce](https://github.com/googleapis/python-essential-contacts/commit/f5ffbce9df326bb39a343f242d14e47f47895c4c))
* require python 3.7+ ([#128](https://github.com/googleapis/python-essential-contacts/issues/128)) ([e1c5c59](https://github.com/googleapis/python-essential-contacts/commit/e1c5c59ab261512f7205b7d474831bc2110db9ae))

## [1.1.2](https://github.com/googleapis/python-essential-contacts/compare/v1.1.1...v1.1.2) (2022-06-03)


### Bug Fixes

* **deps:** require protobuf <4.0.0dev ([#117](https://github.com/googleapis/python-essential-contacts/issues/117)) ([4830d80](https://github.com/googleapis/python-essential-contacts/commit/4830d8065cfbd169848f32d8a116ec4c37e94801))


### Documentation

* fix changelog header to consistent size ([#116](https://github.com/googleapis/python-essential-contacts/issues/116)) ([4a32ee2](https://github.com/googleapis/python-essential-contacts/commit/4a32ee2bd1474fb076fba41ee64b6fa3c2b1c52a))

## [1.1.1](https://github.com/googleapis/python-essential-contacts/compare/v1.1.0...v1.1.1) (2022-03-05)


### Bug Fixes

* **deps:** require google-api-core>=1.31.5, >=2.3.2 ([#91](https://github.com/googleapis/python-essential-contacts/issues/91)) ([df2d751](https://github.com/googleapis/python-essential-contacts/commit/df2d75101028d691b40dca51dd8cc3e36bfd9483))

## [1.1.0](https://github.com/googleapis/python-essential-contacts/compare/v1.0.1...v1.1.0) (2022-02-26)


### Features

* add api key support ([#78](https://github.com/googleapis/python-essential-contacts/issues/78)) ([e9014c4](https://github.com/googleapis/python-essential-contacts/commit/e9014c4615aee317b3887e743ce93393675579e8))


### Bug Fixes

* resolve DuplicateCredentialArgs error when using credentials_file ([#81](https://github.com/googleapis/python-essential-contacts/issues/81)) ([17fc687](https://github.com/googleapis/python-essential-contacts/commit/17fc687330360f000982a5b6bd5460693bc7cb3c))

## [1.0.1](https://www.github.com/googleapis/python-essential-contacts/compare/v1.0.0...v1.0.1) (2021-11-01)


### Bug Fixes

* **deps:** drop packaging dependency ([81ae849](https://www.github.com/googleapis/python-essential-contacts/commit/81ae849e2bf9dbd41f23c3846f3a54177e615ad5))
* **deps:** require google-api-core >= 1.28.0 ([81ae849](https://www.github.com/googleapis/python-essential-contacts/commit/81ae849e2bf9dbd41f23c3846f3a54177e615ad5))


### Documentation

* list oneofs in docstring ([81ae849](https://www.github.com/googleapis/python-essential-contacts/commit/81ae849e2bf9dbd41f23c3846f3a54177e615ad5))

## [1.0.0](https://www.github.com/googleapis/python-essential-contacts/compare/v0.4.0...v1.0.0) (2021-10-25)


### Features

* bump release level to production/stable ([#60](https://www.github.com/googleapis/python-essential-contacts/issues/60)) ([0729bc5](https://www.github.com/googleapis/python-essential-contacts/commit/0729bc5c97019d980ce55db73919b76542844576))

## [0.4.0](https://www.github.com/googleapis/python-essential-contacts/compare/v0.3.0...v0.4.0) (2021-10-18)


### Features

* add support for python 3.10 ([#54](https://www.github.com/googleapis/python-essential-contacts/issues/54)) ([74cb082](https://www.github.com/googleapis/python-essential-contacts/commit/74cb0823f8fd16b198c4de71c5df4105736e2d18))

## [0.3.0](https://www.github.com/googleapis/python-essential-contacts/compare/v0.2.4...v0.3.0) (2021-10-08)


### Features

* add context manager support in client ([#51](https://www.github.com/googleapis/python-essential-contacts/issues/51)) ([87911bc](https://www.github.com/googleapis/python-essential-contacts/commit/87911bcb578511d49b1263fc4e3c1c74c328d59a))

## [0.2.4](https://www.github.com/googleapis/python-essential-contacts/compare/v0.2.3...v0.2.4) (2021-10-04)


### Bug Fixes

* improper types in pagers generation ([831f18a](https://www.github.com/googleapis/python-essential-contacts/commit/831f18afd43d83310699352e7467641c4dc9a79a))

## [0.2.3](https://www.github.com/googleapis/python-essential-contacts/compare/v0.2.2...v0.2.3) (2021-09-24)


### Bug Fixes

* add 'dict' annotation type to 'request' ([9fdb6bf](https://www.github.com/googleapis/python-essential-contacts/commit/9fdb6bfa9457ec4faf0463920c08c5eb2bd1407b))

## [0.2.2](https://www.github.com/googleapis/python-essential-contacts/compare/v0.2.1...v0.2.2) (2021-07-29)


### Bug Fixes

* enable self signed jwt for grpc ([#27](https://www.github.com/googleapis/python-essential-contacts/issues/27)) ([fdbaa0e](https://www.github.com/googleapis/python-essential-contacts/commit/fdbaa0e78a35657c36b6ec25dbea113cd18e98b0))


### Documentation

* add Samples section to CONTRIBUTING.rst ([#23](https://www.github.com/googleapis/python-essential-contacts/issues/23)) ([a3e6040](https://www.github.com/googleapis/python-essential-contacts/commit/a3e6040d854e213620031c65276997dd39bce428))


### Miscellaneous Chores

* release as 0.2.2 ([#28](https://www.github.com/googleapis/python-essential-contacts/issues/28)) ([e1ec288](https://www.github.com/googleapis/python-essential-contacts/commit/e1ec2887af5a87395c7af79e07189b35ee13d85f))

## [0.2.1](https://www.github.com/googleapis/python-essential-contacts/compare/v0.2.0...v0.2.1) (2021-07-21)


### Bug Fixes

* **deps:** pin 'google-{api,cloud}-core', 'google-auth' to allow 2.x versions ([#22](https://www.github.com/googleapis/python-essential-contacts/issues/22)) ([926e1ea](https://www.github.com/googleapis/python-essential-contacts/commit/926e1ea935ada48c24cef48df201e279e692e97a))

## [0.2.0](https://www.github.com/googleapis/python-essential-contacts/compare/v0.1.1...v0.2.0) (2021-07-14)


### Features

* add always_use_jwt_access ([#14](https://www.github.com/googleapis/python-essential-contacts/issues/14)) ([66e7ee0](https://www.github.com/googleapis/python-essential-contacts/commit/66e7ee0f82527e33c708949088493ad90e634fb1))


### Bug Fixes

* disable always_use_jwt_access ([#18](https://www.github.com/googleapis/python-essential-contacts/issues/18)) ([fcc8156](https://www.github.com/googleapis/python-essential-contacts/commit/fcc815666514d9827c12507a4e601a409bce2235))


### Documentation

* omit mention of Python 2.7 in 'CONTRIBUTING.rst' ([#1127](https://www.github.com/googleapis/python-essential-contacts/issues/1127)) ([#9](https://www.github.com/googleapis/python-essential-contacts/issues/9)) ([31ae5a1](https://www.github.com/googleapis/python-essential-contacts/commit/31ae5a198e8844bfcc57283da8b26bcef17d6814)), closes [#1126](https://www.github.com/googleapis/python-essential-contacts/issues/1126)

## [0.1.1](https://www.github.com/googleapis/python-essential-contacts/compare/v0.1.0...v0.1.1) (2021-06-16)


### Bug Fixes

* exclude docs and tests from package ([#6](https://www.github.com/googleapis/python-essential-contacts/issues/6)) ([40c2402](https://www.github.com/googleapis/python-essential-contacts/commit/40c2402563118085e92cf9039e5f7be953ae57e8))

## 0.1.0 (2021-06-02)


### Features

* generate v1 ([4a7876b](https://www.github.com/googleapis/python-essential-contacts/commit/4a7876b5636917bae00d5947bf837bdfe042adfa))

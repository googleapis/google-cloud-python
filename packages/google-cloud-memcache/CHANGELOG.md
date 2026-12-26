# Changelog

[PyPI History][1]

[1]: https://pypi.org/project/google-cloud-memcache/#history

## [1.17.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.17.0...google-cloud-memcache-v1.17.1) (2026-12-26)


### Documentation

* drop redundant Supported Python Versions section from generated READMEs ([#19658](https://github.com/googleapis/google-cloud-python/issues/19658)) ([f097684](https://github.com/googleapis/google-cloud-python/commit/f09768472b8e17ba917c4f1d8f6e1ea7da36e07d))

## [1.17.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.16.0...google-cloud-memcache-v1.17.0) (2026-10-01)


### Features

* declare Python3.15 support ([8775794](https://github.com/googleapis/google-cloud-python/commit/8775794508e17150023c8e7152543410014458bf))

## [1.16.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.15.0...google-cloud-memcache-v1.16.0) (2026-06-22)


### Features

* regenerate google-cloud-[k-n] packages ([#17074](https://github.com/googleapis/google-cloud-python/issues/17074)) ([ec54f78](https://github.com/googleapis/google-cloud-python/commit/ec54f78e37bb3b48e0794d544784b99fa13d6f85))

## [1.15.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.14.0...google-cloud-memcache-v1.15.0) (2026-03-26)


### Features

* Allow Protobuf 7.x ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* update image to us-central1-docker.pkg.dev/cloud-sdk-librarian-prod/images-prod/python-librarian-generator@sha256:f5426423676c75008c2135037e7b98f78cbb99f78b3c46fe043b6897be92d836 ([3654fe76d755dd8db62ece81d5770ec58b3624df](https://github.com/googleapis/google-cloud-python/commit/3654fe76d755dd8db62ece81d5770ec58b3624df))


### Bug Fixes

* Require Python 3.9 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Require google-api-core >= 2.11.0 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Improve type checking ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))

## [1.14.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.13.0...google-cloud-memcache-v1.14.0) (2026-01-09)


### Features

* auto-enable mTLS when supported certificates are detected ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))
* check Python and dependency versions in generated GAPICs ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))

## [1.13.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.12.2...google-cloud-memcache-v1.13.0) (2025-10-20)


### Features

* Add support for Python 3.14  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))


### Bug Fixes

* Deprecate credentials_file argument  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))

## [1.12.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.12.1...google-cloud-memcache-v1.12.2) (2025-06-11)


### Documentation

* Update import statement example in README ([868b006](https://github.com/googleapis/google-cloud-python/commit/868b0069baf1a4bf6705986e0b6885419b35cdcc))

## [1.12.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.12.0...google-cloud-memcache-v1.12.1) (2025-03-15)


### Bug Fixes

* [Many APIs] Allow Protobuf 6.x ([c8bbf32](https://github.com/googleapis/google-cloud-python/commit/c8bbf32606e790b559b261bf96700c76b6e2bfce))
* remove setup.cfg configuration for creating universal wheels ([#13659](https://github.com/googleapis/google-cloud-python/issues/13659)) ([59bfd42](https://github.com/googleapis/google-cloud-python/commit/59bfd42cf8a2eaeed696a7504890bce5aae815ce))

## [1.12.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.11.0...google-cloud-memcache-v1.12.0) (2025-02-12)


### Features

* Add REST Interceptors which support reading metadata ([a0910dd](https://github.com/googleapis/google-cloud-python/commit/a0910dd51541d238bc5fcf10159066ddfd928579))
* Add support for reading selective GAPIC generation methods from service YAML ([a0910dd](https://github.com/googleapis/google-cloud-python/commit/a0910dd51541d238bc5fcf10159066ddfd928579))

## [1.11.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.10.1...google-cloud-memcache-v1.11.0) (2024-12-12)


### Features

* Add support for opt-in debug logging ([feb5c03](https://github.com/googleapis/google-cloud-python/commit/feb5c0348d0efbe5d3c01d5470f2daaef5302842))


### Bug Fixes

* Fix typing issue with gRPC metadata when key ends in -bin ([feb5c03](https://github.com/googleapis/google-cloud-python/commit/feb5c0348d0efbe5d3c01d5470f2daaef5302842))

## [1.10.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.10.0...google-cloud-memcache-v1.10.1) (2024-11-11)


### Bug Fixes

* disable universe-domain validation ([#13243](https://github.com/googleapis/google-cloud-python/issues/13243)) ([d794dec](https://github.com/googleapis/google-cloud-python/commit/d794dec5eff5f23a1ff926012bf9e6cad719e020))

## [1.10.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.9.5...google-cloud-memcache-v1.10.0) (2024-10-24)


### Features

* Add support for Python 3.13 ([#13207](https://github.com/googleapis/google-cloud-python/issues/13207)) ([ceb9be8](https://github.com/googleapis/google-cloud-python/commit/ceb9be8f89ac7355d842bac1d77b2926eb0b649c))

## [1.9.5](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.9.4...google-cloud-memcache-v1.9.5) (2024-07-30)


### Bug Fixes

* Retry and timeout values do not propagate in requests during pagination ([d95af77](https://github.com/googleapis/google-cloud-python/commit/d95af77248f0935a5fe3dba1fccc75124c8b1451))

## [1.9.4](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.9.3...google-cloud-memcache-v1.9.4) (2024-07-08)


### Bug Fixes

* Allow Protobuf 5.x ([#12867](https://github.com/googleapis/google-cloud-python/issues/12867)) ([3362176](https://github.com/googleapis/google-cloud-python/commit/33621762b989106ccf85adb538cf531c513a746c))

## [1.9.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.9.2...google-cloud-memcache-v1.9.3) (2024-03-05)


### Bug Fixes

* **deps:** Exclude google-auth 2.24.0 and 2.25.0 ([#12385](https://github.com/googleapis/google-cloud-python/issues/12385)) ([d50f4d0](https://github.com/googleapis/google-cloud-python/commit/d50f4d042774e2f12e9fe03459eae9ce91247df3))

## [1.9.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.9.1...google-cloud-memcache-v1.9.2) (2024-02-22)


### Bug Fixes

* **deps:** [Many APIs] Require `google-api-core&gt;=1.34.1` ([#12307](https://github.com/googleapis/google-cloud-python/issues/12307)) ([be87bc4](https://github.com/googleapis/google-cloud-python/commit/be87bc4a33fe32a512448a42246c9873da88269f))
* fix ValueError in test__validate_universe_domain ([7c2f2c2](https://github.com/googleapis/google-cloud-python/commit/7c2f2c29d74c9584efc42ddfe8bc098a594391a2))

## [1.9.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.9.0...google-cloud-memcache-v1.9.1) (2024-02-06)


### Bug Fixes

* Add google-auth as a direct dependency ([27dceb9](https://github.com/googleapis/google-cloud-python/commit/27dceb901cb9bf28da82925ad382ce7c58e91f38))
* Add staticmethod decorator to _get_client_cert_source and _get_api_endpoint ([27dceb9](https://github.com/googleapis/google-cloud-python/commit/27dceb901cb9bf28da82925ad382ce7c58e91f38))
* Resolve AttributeError 'Credentials' object has no attribute 'universe_domain' ([27dceb9](https://github.com/googleapis/google-cloud-python/commit/27dceb901cb9bf28da82925ad382ce7c58e91f38))

## [1.9.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.8.0...google-cloud-memcache-v1.9.0) (2024-02-01)


### Features

* Allow users to explicitly configure universe domain ([#12241](https://github.com/googleapis/google-cloud-python/issues/12241)) ([aae72f5](https://github.com/googleapis/google-cloud-python/commit/aae72f5e6c7d48e777fdf68d1012b2b51b912bad))

## [1.8.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.7.3...google-cloud-memcache-v1.8.0) (2023-12-07)


### Features

* Add support for python 3.12 ([f46b37f](https://github.com/googleapis/google-cloud-python/commit/f46b37f825f96add7b127282414346c1a1a96231))
* Introduce compatibility with native namespace packages ([f46b37f](https://github.com/googleapis/google-cloud-python/commit/f46b37f825f96add7b127282414346c1a1a96231))


### Bug Fixes

* Require proto-plus &gt;= 1.22.3 ([f46b37f](https://github.com/googleapis/google-cloud-python/commit/f46b37f825f96add7b127282414346c1a1a96231))
* Use `retry_async` instead of `retry` in async client ([f46b37f](https://github.com/googleapis/google-cloud-python/commit/f46b37f825f96add7b127282414346c1a1a96231))

## [1.7.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.7.2...google-cloud-memcache-v1.7.3) (2023-09-19)


### Documentation

* Minor formatting ([1ae610b](https://github.com/googleapis/google-cloud-python/commit/1ae610bb3b321ceac7bd23a455a002e39645d84f))

## [1.7.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-memcache-v1.7.1...google-cloud-memcache-v1.7.2) (2023-07-05)


### Bug Fixes

* Add async context manager return types ([#11446](https://github.com/googleapis/google-cloud-python/issues/11446)) ([37682b7](https://github.com/googleapis/google-cloud-python/commit/37682b7793cfe0dcb27963fea7e474b3b85571c9))

## [1.7.1](https://github.com/googleapis/python-memcache/compare/v1.7.0...v1.7.1) (2023-03-23)


### Documentation

* Fix formatting of request arg in docstring ([#251](https://github.com/googleapis/python-memcache/issues/251)) ([dac4ef6](https://github.com/googleapis/python-memcache/commit/dac4ef673c0ff54178ee4e204e64c516cbdf392a))

## [1.7.0](https://github.com/googleapis/python-memcache/compare/v1.6.1...v1.7.0) (2023-02-16)


### Features

* Enable "rest" transport in Python for services supporting numeric enums ([#245](https://github.com/googleapis/python-memcache/issues/245)) ([f702f7a](https://github.com/googleapis/python-memcache/commit/f702f7a08d7a31689e400969d23e4a1d8637dd41))

## [1.6.1](https://github.com/googleapis/python-memcache/compare/v1.6.0...v1.6.1) (2023-01-20)


### Bug Fixes

* Add context manager return types ([29246d4](https://github.com/googleapis/python-memcache/commit/29246d4f4dc201a3faab34b3cb16f8629289be82))


### Documentation

* Add documentation for enums ([29246d4](https://github.com/googleapis/python-memcache/commit/29246d4f4dc201a3faab34b3cb16f8629289be82))

## [1.6.0](https://github.com/googleapis/python-memcache/compare/v1.5.0...v1.6.0) (2023-01-10)


### Features

* Add support for python 3.11 ([#236](https://github.com/googleapis/python-memcache/issues/236)) ([36b98c5](https://github.com/googleapis/python-memcache/commit/36b98c5e33ea1f707d45d1e0d4cf91032d789a6e))

## [1.5.0](https://github.com/googleapis/python-memcache/compare/v1.4.4...v1.5.0) (2022-12-14)


### Features

* Add support for `google.cloud.memcache.__version__` ([c9c771a](https://github.com/googleapis/python-memcache/commit/c9c771af7c188c8c3ce66113b41a475d290aa6c2))
* Add typing to proto.Message based class attributes ([c9c771a](https://github.com/googleapis/python-memcache/commit/c9c771af7c188c8c3ce66113b41a475d290aa6c2))
* Maintenance schedules ([c9c771a](https://github.com/googleapis/python-memcache/commit/c9c771af7c188c8c3ce66113b41a475d290aa6c2))


### Bug Fixes

* Add dict typing for client_options ([c9c771a](https://github.com/googleapis/python-memcache/commit/c9c771af7c188c8c3ce66113b41a475d290aa6c2))
* **deps:** Require google-api-core &gt;=1.34.0, >=2.11.0  ([b1f7a36](https://github.com/googleapis/python-memcache/commit/b1f7a36fa9649dcd345220f692c29f676d858cdc))
* Drop usage of pkg_resources ([b1f7a36](https://github.com/googleapis/python-memcache/commit/b1f7a36fa9649dcd345220f692c29f676d858cdc))
* Fix timeout default values ([b1f7a36](https://github.com/googleapis/python-memcache/commit/b1f7a36fa9649dcd345220f692c29f676d858cdc))


### Documentation

* **samples:** Snippetgen handling of repeated enum field ([c9c771a](https://github.com/googleapis/python-memcache/commit/c9c771af7c188c8c3ce66113b41a475d290aa6c2))
* **samples:** Snippetgen should call await on the operation coroutine before calling result ([b1f7a36](https://github.com/googleapis/python-memcache/commit/b1f7a36fa9649dcd345220f692c29f676d858cdc))

## [1.4.4](https://github.com/googleapis/python-memcache/compare/v1.4.3...v1.4.4) (2022-10-07)


### Bug Fixes

* **deps:** Allow protobuf 3.19.5 ([#224](https://github.com/googleapis/python-memcache/issues/224)) ([90a04d3](https://github.com/googleapis/python-memcache/commit/90a04d303717f9a3decf88fc7516e788f57c2a2f))

## [1.4.3](https://github.com/googleapis/python-memcache/compare/v1.4.2...v1.4.3) (2022-09-29)


### Bug Fixes

* **deps:** Require protobuf >= 3.20.2 ([#222](https://github.com/googleapis/python-memcache/issues/222)) ([2394f74](https://github.com/googleapis/python-memcache/commit/2394f7477a593b9c7271a581f02f8d570160a23d))

## [1.4.2](https://github.com/googleapis/python-memcache/compare/v1.4.1...v1.4.2) (2022-08-11)


### Bug Fixes

* **deps:** allow protobuf < 5.0.0 ([#207](https://github.com/googleapis/python-memcache/issues/207)) ([8a21a06](https://github.com/googleapis/python-memcache/commit/8a21a069eae8ad4e3b0f33012d1f50cf547baafd))
* **deps:** require proto-plus >= 1.22.0 ([8a21a06](https://github.com/googleapis/python-memcache/commit/8a21a069eae8ad4e3b0f33012d1f50cf547baafd))

## [1.4.1](https://github.com/googleapis/python-memcache/compare/v1.4.0...v1.4.1) (2022-07-13)


### Bug Fixes

* **deps:** require google-api-core>=1.32.0,>=2.8.0 ([#199](https://github.com/googleapis/python-memcache/issues/199)) ([aa7978e](https://github.com/googleapis/python-memcache/commit/aa7978edd9b6fbe831775622ed3066e39112c2b1))

## [1.4.0](https://github.com/googleapis/python-memcache/compare/v1.3.2...v1.4.0) (2022-07-06)


### Features

* add audience parameter ([9ef3f98](https://github.com/googleapis/python-memcache/commit/9ef3f98e1fb6d73ff9a0f3a9dc9fd74c60ba8c78))


### Bug Fixes

* **deps:** require google-api-core >= 2.8.0 ([#194](https://github.com/googleapis/python-memcache/issues/194)) ([9ef3f98](https://github.com/googleapis/python-memcache/commit/9ef3f98e1fb6d73ff9a0f3a9dc9fd74c60ba8c78))
* exclude tests directory in packaging ([#195](https://github.com/googleapis/python-memcache/issues/195)) ([bfc330b](https://github.com/googleapis/python-memcache/commit/bfc330ba0db806ae59a1880414fb6404d78c3ea1))
* require python 3.7+ ([#198](https://github.com/googleapis/python-memcache/issues/198)) ([a792592](https://github.com/googleapis/python-memcache/commit/a792592877e7ff83d5afe631dcf4d2246d33966c))

## [1.3.2](https://github.com/googleapis/python-memcache/compare/v1.3.1...v1.3.2) (2022-06-06)


### Bug Fixes

* **deps:** require protobuf <4.0.0dev ([#184](https://github.com/googleapis/python-memcache/issues/184)) ([acc06a7](https://github.com/googleapis/python-memcache/commit/acc06a7c8564d272617a66456ac2a002b463443f))


### Documentation

* fix changelog header to consistent size ([#183](https://github.com/googleapis/python-memcache/issues/183)) ([3647e5f](https://github.com/googleapis/python-memcache/commit/3647e5f70d1d43e388d25f11fee9d730c453732d))

## [1.3.1](https://github.com/googleapis/python-memcache/compare/v1.3.0...v1.3.1) (2022-03-05)


### Bug Fixes

* **deps:** require google-api-core>=1.31.5, >=2.3.2 ([#150](https://github.com/googleapis/python-memcache/issues/150)) ([fba1303](https://github.com/googleapis/python-memcache/commit/fba130344bb07512d8fc0355c2c2da158d9be8ff))
* **deps:** require proto-plus>=1.15.0 ([fba1303](https://github.com/googleapis/python-memcache/commit/fba130344bb07512d8fc0355c2c2da158d9be8ff))

## [1.3.0](https://github.com/googleapis/python-memcache/compare/v1.2.1...v1.3.0) (2022-02-26)


### Features

* add api key support ([#135](https://github.com/googleapis/python-memcache/issues/135)) ([ef5104e](https://github.com/googleapis/python-memcache/commit/ef5104e0922d980c0023b65665f29f27c14cddcc))


### Bug Fixes

* resolve DuplicateCredentialArgs error when using credentials_file ([5f8a2b4](https://github.com/googleapis/python-memcache/commit/5f8a2b4fe5fcc0c4a2be6b9f8529f4ceacbf6421))

## [1.2.1](https://www.github.com/googleapis/python-memcache/compare/v1.2.0...v1.2.1) (2021-11-01)


### Bug Fixes

* **deps:** drop packaging dependency ([5159fe9](https://www.github.com/googleapis/python-memcache/commit/5159fe99b200979b54ce76633a7b8cda87931eee))
* **deps:** require google-api-core >= 1.28.0 ([5159fe9](https://www.github.com/googleapis/python-memcache/commit/5159fe99b200979b54ce76633a7b8cda87931eee))


### Documentation

* list oneofs in docstring ([5159fe9](https://www.github.com/googleapis/python-memcache/commit/5159fe99b200979b54ce76633a7b8cda87931eee))

## [1.2.0](https://www.github.com/googleapis/python-memcache/compare/v1.1.3...v1.2.0) (2021-10-12)


### Features

* add context manager support in client ([#111](https://www.github.com/googleapis/python-memcache/issues/111)) ([a385b99](https://www.github.com/googleapis/python-memcache/commit/a385b993b2473a01256042cc2c560f872c6b8c13))

## [1.1.3](https://www.github.com/googleapis/python-memcache/compare/v1.1.2...v1.1.3) (2021-09-30)


### Bug Fixes

* improper types in pagers generation ([3680bac](https://www.github.com/googleapis/python-memcache/commit/3680bac8c702cc0313b06dbec3c0c6512ac4a58a))

## [1.1.2](https://www.github.com/googleapis/python-memcache/compare/v1.1.1...v1.1.2) (2021-09-24)


### Bug Fixes

* add 'dict' annotation type to 'request' ([c56fbee](https://www.github.com/googleapis/python-memcache/commit/c56fbee0ffedac37a80bca5ca3028c53753ada5a))

## [1.1.1](https://www.github.com/googleapis/python-memcache/compare/v1.1.0...v1.1.1) (2021-07-26)


### Bug Fixes

* **deps:** pin 'google-{api,cloud}-core', 'google-auth' to allow 2.x versions ([#82](https://www.github.com/googleapis/python-memcache/issues/82)) ([d4f2c96](https://www.github.com/googleapis/python-memcache/commit/d4f2c965c13c28f97bda9aa8ab570529747bd68d))
* enable self signed jwt for grpc ([#88](https://www.github.com/googleapis/python-memcache/issues/88)) ([0ddd8eb](https://www.github.com/googleapis/python-memcache/commit/0ddd8eb6c91b799d443e4d09a20adcd25d9ef70a))


### Documentation

* add Samples section to CONTRIBUTING.rst ([#83](https://www.github.com/googleapis/python-memcache/issues/83)) ([9471485](https://www.github.com/googleapis/python-memcache/commit/94714851060def4b68ec065ae435b71ce94f41bc))


### Miscellaneous Chores

* release as 1.1.1 ([#87](https://www.github.com/googleapis/python-memcache/issues/87)) ([3182207](https://www.github.com/googleapis/python-memcache/commit/31822078c9a27c26f303f51106ccb0af587a35e4))

## [1.1.0](https://www.github.com/googleapis/python-memcache/compare/v1.0.0...v1.1.0) (2021-06-30)


### Features

* add always_use_jwt_access ([#79](https://www.github.com/googleapis/python-memcache/issues/79)) ([e7f03bb](https://www.github.com/googleapis/python-memcache/commit/e7f03bb915eb523afcb72ec0d2dd275739f485e5))
* support self-signed JWT flow for service accounts ([2d1aaf4](https://www.github.com/googleapis/python-memcache/commit/2d1aaf439d096857a727752ae129852b279c3658))


### Bug Fixes

* add async client to %name_%version/init.py ([2d1aaf4](https://www.github.com/googleapis/python-memcache/commit/2d1aaf439d096857a727752ae129852b279c3658))


### Documentation

* omit mention of Python 2.7 in 'CONTRIBUTING.rst' ([#1127](https://www.github.com/googleapis/python-memcache/issues/1127)) ([#70](https://www.github.com/googleapis/python-memcache/issues/70)) ([f273025](https://www.github.com/googleapis/python-memcache/commit/f273025fedad32be0b766e40ab99b445f529cd13))

## [1.0.0](https://www.github.com/googleapis/python-memcache/compare/v0.3.0...v1.0.0) (2021-05-28)


### Features

* bump release level to production/stable ([#59](https://www.github.com/googleapis/python-memcache/issues/59)) ([b8d9394](https://www.github.com/googleapis/python-memcache/commit/b8d9394dd34b97ddd68f8c73a5f516ba5294a70c))
* support self-signed JWT flow for service accounts ([2ad1bfb](https://www.github.com/googleapis/python-memcache/commit/2ad1bfbee1f847c1b150b0e1595faba63f42d768))


### Bug Fixes

* add async client to %name_%version/init.py ([2ad1bfb](https://www.github.com/googleapis/python-memcache/commit/2ad1bfbee1f847c1b150b0e1595faba63f42d768))


### Miscellaneous Chores

* release 1.0.0 ([#62](https://www.github.com/googleapis/python-memcache/issues/62)) ([829a7b7](https://www.github.com/googleapis/python-memcache/commit/829a7b7b0cfedb3a18a61158d7aa949b178ae4fe))

## [0.3.0](https://www.github.com/googleapis/python-memcache/compare/v0.2.0...v0.3.0) (2021-02-10)


### Features

* add async client ([#26](https://www.github.com/googleapis/python-memcache/issues/26)) ([0bbc337](https://www.github.com/googleapis/python-memcache/commit/0bbc337594e2a44c51a5b372670d72499592e2e0))
* generate v1 ([#37](https://www.github.com/googleapis/python-memcache/issues/37)) ([7945daf](https://www.github.com/googleapis/python-memcache/commit/7945dafbbee1b21efc733e079044db77e880a10a))

## [0.2.0](https://www.github.com/googleapis/python-memcache/compare/v0.1.0...v0.2.0) (2020-05-28)


### Features

* add mtls support ([#7](https://www.github.com/googleapis/python-memcache/issues/7)) ([669d2a9](https://www.github.com/googleapis/python-memcache/commit/669d2a985877971fb6c1eb0ad97806fbcfcc7399))

## 0.1.0 (2020-03-03)


### Features

* generate v1beta2 ([8b4b6d8](https://www.github.com/googleapis/python-memcache/commit/8b4b6d888b5181deedc87436165e1ed327fe26f5))

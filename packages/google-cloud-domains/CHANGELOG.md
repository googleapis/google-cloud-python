# Changelog

[PyPI History][1]

[1]: https://pypi.org/project/google-cloud-domains/#history

## [1.15.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.15.0...google-cloud-domains-v1.15.1) (2026-12-26)


### Documentation

* drop redundant Supported Python Versions section from generated READMEs ([#19658](https://github.com/googleapis/google-cloud-python/issues/19658)) ([f097684](https://github.com/googleapis/google-cloud-python/commit/f09768472b8e17ba917c4f1d8f6e1ea7da36e07d))

## [1.15.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.14.0...google-cloud-domains-v1.15.0) (2026-10-01)


### Features

* declare Python3.15 support ([8775794](https://github.com/googleapis/google-cloud-python/commit/8775794508e17150023c8e7152543410014458bf))

## [1.14.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.13.0...google-cloud-domains-v1.14.0) (2026-06-02)


### Features

* regenerate google-cloud-d packages (#17092) ([d49a2b9412b4ee9105125db36104a3e18344e0ad](https://github.com/googleapis/google-cloud-python/commit/d49a2b9412b4ee9105125db36104a3e18344e0ad))

## [1.13.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.12.0...google-cloud-domains-v1.13.0) (2026-03-26)


### Features

* Allow Protobuf 7.x ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* update image to us-central1-docker.pkg.dev/cloud-sdk-librarian-prod/images-prod/python-librarian-generator@sha256:f5426423676c75008c2135037e7b98f78cbb99f78b3c46fe043b6897be92d836 ([3654fe76d755dd8db62ece81d5770ec58b3624df](https://github.com/googleapis/google-cloud-python/commit/3654fe76d755dd8db62ece81d5770ec58b3624df))


### Bug Fixes

* Require Python 3.9 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Require google-api-core >= 2.11.0 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Improve type checking ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))

## [1.12.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.11.0...google-cloud-domains-v1.12.0) (2026-01-08)


### Features

* auto-enable mTLS when supported certificates are detected ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))
* check Python and dependency versions in generated GAPICs ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))

## [1.11.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.10.2...google-cloud-domains-v1.11.0) (2025-10-16)


### Features

* Add support for Python 3.14  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))


### Bug Fixes

* Deprecate credentials_file argument  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))

## [1.10.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.10.1...google-cloud-domains-v1.10.2) (2025-06-11)


### Documentation

* Update import statement example in README ([3d5bc37](https://github.com/googleapis/google-cloud-python/commit/3d5bc3782da6b37742ae83802de8a8b6db96fe29))

## [1.10.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.10.0...google-cloud-domains-v1.10.1) (2025-03-15)


### Bug Fixes

* [Many APIs] Allow Protobuf 6.x ([feb5353](https://github.com/googleapis/google-cloud-python/commit/feb53532240bb70a94b359b519f0f41f95875a33))
* remove setup.cfg configuration for creating universal wheels ([#13659](https://github.com/googleapis/google-cloud-python/issues/13659)) ([59bfd42](https://github.com/googleapis/google-cloud-python/commit/59bfd42cf8a2eaeed696a7504890bce5aae815ce))

## [1.10.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.9.0...google-cloud-domains-v1.10.0) (2025-02-12)


### Features

* Add REST Interceptors which support reading metadata ([e92d527](https://github.com/googleapis/google-cloud-python/commit/e92d52797ffbce45d033eb81af24e0cad32baa55))
* Add support for reading selective GAPIC generation methods from service YAML ([e92d527](https://github.com/googleapis/google-cloud-python/commit/e92d52797ffbce45d033eb81af24e0cad32baa55))

## [1.9.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.8.1...google-cloud-domains-v1.9.0) (2024-12-12)


### Features

* Add support for opt-in debug logging ([819e8fb](https://github.com/googleapis/google-cloud-python/commit/819e8fb3159c39f6c8eb6d7c0b75927134d6ceb2))


### Bug Fixes

* Fix typing issue with gRPC metadata when key ends in -bin ([819e8fb](https://github.com/googleapis/google-cloud-python/commit/819e8fb3159c39f6c8eb6d7c0b75927134d6ceb2))

## [1.8.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.8.0...google-cloud-domains-v1.8.1) (2024-11-11)


### Bug Fixes

* disable universe-domain validation ([#13242](https://github.com/googleapis/google-cloud-python/issues/13242)) ([b479ff8](https://github.com/googleapis/google-cloud-python/commit/b479ff841ed93a18393a188ee1d72edf9fb729ec))

## [1.8.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.7.5...google-cloud-domains-v1.8.0) (2024-10-24)


### Features

* Add support for Python 3.13 ([#13204](https://github.com/googleapis/google-cloud-python/issues/13204)) ([2605ae0](https://github.com/googleapis/google-cloud-python/commit/2605ae0c5f9558657b67c94d80ddcc3e45b93b5d))

## [1.7.5](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.7.4...google-cloud-domains-v1.7.5) (2024-07-30)


### Bug Fixes

* Retry and timeout values do not propagate in requests during pagination ([ba1064f](https://github.com/googleapis/google-cloud-python/commit/ba1064fd6a63ccbe8a390c0026f32c5772c728a5))

## [1.7.4](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.7.3...google-cloud-domains-v1.7.4) (2024-07-08)


### Bug Fixes

* Allow Protobuf 5.x ([#12866](https://github.com/googleapis/google-cloud-python/issues/12866)) ([40e1810](https://github.com/googleapis/google-cloud-python/commit/40e18101eaaeefe4baa090c3b4f7a96209ea5735))

## [1.7.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.7.2...google-cloud-domains-v1.7.3) (2024-03-05)


### Bug Fixes

* **deps:** Exclude google-auth 2.24.0 and 2.25.0 ([#12384](https://github.com/googleapis/google-cloud-python/issues/12384)) ([c69966f](https://github.com/googleapis/google-cloud-python/commit/c69966fa7aac2cba4e22513e4a053b3754f8ea5e))

## [1.7.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.7.1...google-cloud-domains-v1.7.2) (2024-02-22)


### Bug Fixes

* [Many APIs] fix `ValueError` in `test__validate_universe_domain` ([#12283](https://github.com/googleapis/google-cloud-python/issues/12283)) ([f20b41a](https://github.com/googleapis/google-cloud-python/commit/f20b41ac35b02a40135b83edfe819ff7a355ab21))
* **deps:** [Many APIs] Require `google-api-core&gt;=1.34.1` ([#12306](https://github.com/googleapis/google-cloud-python/issues/12306)) ([1e787f2](https://github.com/googleapis/google-cloud-python/commit/1e787f2079ac41ce634c7b90f02a6597cecb64be))

## [1.7.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.7.0...google-cloud-domains-v1.7.1) (2024-02-06)


### Bug Fixes

* Add google-auth as a direct dependency ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))
* Add staticmethod decorator to _get_client_cert_source and _get_api_endpoint ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))
* Resolve AttributeError 'Credentials' object has no attribute 'universe_domain' ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))

## [1.7.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.6.0...google-cloud-domains-v1.7.0) (2024-02-01)


### Features

* Allow users to explicitly configure universe domain ([#12240](https://github.com/googleapis/google-cloud-python/issues/12240)) ([d51f832](https://github.com/googleapis/google-cloud-python/commit/d51f83298f89dbae23af1a146411b296eba6bba2))

## [1.6.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.5.3...google-cloud-domains-v1.6.0) (2023-12-07)


### Features

* Add support for python 3.12 ([fb6f9db](https://github.com/googleapis/google-cloud-python/commit/fb6f9dbfadfe1a8ca3b236e0cae5c85cf2862f3e))
* Introduce compatibility with native namespace packages ([fb6f9db](https://github.com/googleapis/google-cloud-python/commit/fb6f9dbfadfe1a8ca3b236e0cae5c85cf2862f3e))


### Bug Fixes

* Require proto-plus &gt;= 1.22.3 ([fb6f9db](https://github.com/googleapis/google-cloud-python/commit/fb6f9dbfadfe1a8ca3b236e0cae5c85cf2862f3e))
* Use `retry_async` instead of `retry` in async client ([fb6f9db](https://github.com/googleapis/google-cloud-python/commit/fb6f9dbfadfe1a8ca3b236e0cae5c85cf2862f3e))

## [1.5.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.5.2...google-cloud-domains-v1.5.3) (2023-09-19)


### Documentation

* Minor formatting ([#11632](https://github.com/googleapis/google-cloud-python/issues/11632)) ([dbee08f](https://github.com/googleapis/google-cloud-python/commit/dbee08f2df63e1906ba13b0d3060eec5a80c79e2))

## [1.5.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-domains-v1.5.1...google-cloud-domains-v1.5.2) (2023-07-05)


### Bug Fixes

* Add async context manager return types ([#11446](https://github.com/googleapis/google-cloud-python/issues/11446)) ([37682b7](https://github.com/googleapis/google-cloud-python/commit/37682b7793cfe0dcb27963fea7e474b3b85571c9))

## [1.5.1](https://github.com/googleapis/python-domains/compare/v1.5.0...v1.5.1) (2023-03-23)


### Documentation

* Fix formatting of request arg in docstring ([#201](https://github.com/googleapis/python-domains/issues/201)) ([3054d9f](https://github.com/googleapis/python-domains/commit/3054d9fa04b0d928e125a076547f048f9fabdfdc))

## [1.5.0](https://github.com/googleapis/python-domains/compare/v1.4.1...v1.5.0) (2023-02-19)


### Features

* Enable "rest" transport in Python for services supporting numeric enums ([#195](https://github.com/googleapis/python-domains/issues/195)) ([69b69a0](https://github.com/googleapis/python-domains/commit/69b69a04ef3285d8e1812edc993cdaa4db55eb08))

## [1.4.1](https://github.com/googleapis/python-domains/compare/v1.4.0...v1.4.1) (2023-01-20)


### Bug Fixes

* Add context manager return types ([16f4c42](https://github.com/googleapis/python-domains/commit/16f4c420a15eac5215d559ad054ce3817d7f7819))


### Documentation

* Add documentation for enums ([16f4c42](https://github.com/googleapis/python-domains/commit/16f4c420a15eac5215d559ad054ce3817d7f7819))

## [1.4.0](https://github.com/googleapis/python-domains/compare/v1.3.0...v1.4.0) (2023-01-10)


### Features

* Add support for python 3.11 ([#187](https://github.com/googleapis/python-domains/issues/187)) ([2369d69](https://github.com/googleapis/python-domains/commit/2369d6912f008382fdeaccf2688ca988334b3b9c))

## [1.3.0](https://github.com/googleapis/python-domains/compare/v1.2.3...v1.3.0) (2022-12-15)


### Features

* Add support for `google.cloud.domains.__version__` ([91b157d](https://github.com/googleapis/python-domains/commit/91b157d47f587d28f0617bb21dc6299ec2aa581f))
* Add typing to proto.Message based class attributes ([91b157d](https://github.com/googleapis/python-domains/commit/91b157d47f587d28f0617bb21dc6299ec2aa581f))


### Bug Fixes

* Add dict typing for client_options ([91b157d](https://github.com/googleapis/python-domains/commit/91b157d47f587d28f0617bb21dc6299ec2aa581f))
* **deps:** Require google-api-core &gt;=1.34.0, >=2.11.0  ([dd3c0d7](https://github.com/googleapis/python-domains/commit/dd3c0d73a0ff0bccab0f0fd4768ff672ea2a438b))
* Drop usage of pkg_resources ([dd3c0d7](https://github.com/googleapis/python-domains/commit/dd3c0d73a0ff0bccab0f0fd4768ff672ea2a438b))
* Fix timeout default values ([dd3c0d7](https://github.com/googleapis/python-domains/commit/dd3c0d73a0ff0bccab0f0fd4768ff672ea2a438b))


### Documentation

* **samples:** Snippetgen handling of repeated enum field ([91b157d](https://github.com/googleapis/python-domains/commit/91b157d47f587d28f0617bb21dc6299ec2aa581f))
* **samples:** Snippetgen should call await on the operation coroutine before calling result ([dd3c0d7](https://github.com/googleapis/python-domains/commit/dd3c0d73a0ff0bccab0f0fd4768ff672ea2a438b))

## [1.2.3](https://github.com/googleapis/python-domains/compare/v1.2.2...v1.2.3) (2022-10-07)


### Bug Fixes

* **deps:** Allow protobuf 3.19.5 ([#177](https://github.com/googleapis/python-domains/issues/177)) ([8ef1ff7](https://github.com/googleapis/python-domains/commit/8ef1ff7d5ddd20cd4e488c4421c5beaeb91c9703))

## [1.2.2](https://github.com/googleapis/python-domains/compare/v1.2.1...v1.2.2) (2022-09-29)


### Bug Fixes

* **deps:** Require protobuf >= 3.20.2 ([#175](https://github.com/googleapis/python-domains/issues/175)) ([b96d9f9](https://github.com/googleapis/python-domains/commit/b96d9f944515029de19c240919b94517746a6c05))

## [1.2.1](https://github.com/googleapis/python-domains/compare/v1.2.0...v1.2.1) (2022-08-11)


### Bug Fixes

* **deps:** allow protobuf < 5.0.0 ([#162](https://github.com/googleapis/python-domains/issues/162)) ([38cb2a7](https://github.com/googleapis/python-domains/commit/38cb2a77e5e230daad9dd93619bf8be02859bc39))
* **deps:** require proto-plus >= 1.22.0 ([38cb2a7](https://github.com/googleapis/python-domains/commit/38cb2a77e5e230daad9dd93619bf8be02859bc39))

## [1.2.0](https://github.com/googleapis/python-domains/compare/v1.1.3...v1.2.0) (2022-07-14)


### Features

* add audience parameter ([1f81100](https://github.com/googleapis/python-domains/commit/1f811006bf8610a3b99bc42db360f40749e4f9f5))


### Bug Fixes

* **deps:** require google-api-core>=1.32.0,>=2.8.0 ([#153](https://github.com/googleapis/python-domains/issues/153)) ([1f81100](https://github.com/googleapis/python-domains/commit/1f811006bf8610a3b99bc42db360f40749e4f9f5))
* require python 3.7+ ([#155](https://github.com/googleapis/python-domains/issues/155)) ([c072c18](https://github.com/googleapis/python-domains/commit/c072c181d93eb12dd5ede96030dd27c21d597da8))

## [1.1.3](https://github.com/googleapis/python-domains/compare/v1.1.2...v1.1.3) (2022-06-03)


### Bug Fixes

* **deps:** require protobuf <4.0.0dev ([#144](https://github.com/googleapis/python-domains/issues/144)) ([672ff97](https://github.com/googleapis/python-domains/commit/672ff979ff60527eeda83597bccf77201200119c))


### Documentation

* fix changelog header to consistent size ([#143](https://github.com/googleapis/python-domains/issues/143)) ([00a732d](https://github.com/googleapis/python-domains/commit/00a732d48739196fd891053725a73e3dd6eef570))

## [1.1.2](https://github.com/googleapis/python-domains/compare/v1.1.1...v1.1.2) (2022-05-05)


### Documentation

* fix type in docstring for map fields ([b12a2cd](https://github.com/googleapis/python-domains/commit/b12a2cdfb0906232f035bafbabedfecb0d24a815))

## [1.1.1](https://github.com/googleapis/python-domains/compare/v1.1.0...v1.1.1) (2022-03-05)


### Bug Fixes

* **deps:** require google-api-core>=1.31.5, >=2.3.2 ([#117](https://github.com/googleapis/python-domains/issues/117)) ([e42d933](https://github.com/googleapis/python-domains/commit/e42d933fed8433e44fadf4bba410d65d1e21b491))

## [1.1.0](https://github.com/googleapis/python-domains/compare/v1.0.0...v1.1.0) (2022-02-11)


### Features

* add api key support ([#103](https://github.com/googleapis/python-domains/issues/103)) ([2494a6f](https://github.com/googleapis/python-domains/commit/2494a6f379c911ecdddf1298abfb5ad7863906f1))


### Bug Fixes

* resolve DuplicateCredentialArgs error when using credentials_file ([b0b1620](https://github.com/googleapis/python-domains/commit/b0b1620f6b464688cde4a4586c8b4e939d34839a))

## [1.0.0](https://www.github.com/googleapis/python-domains/compare/v0.4.1...v1.0.0) (2021-12-03)


### Features

* bump release level to production/stable ([#82](https://www.github.com/googleapis/python-domains/issues/82)) ([24606e7](https://www.github.com/googleapis/python-domains/commit/24606e7dd3a90509e702d25edea9b0256420e3ae))

## [0.4.1](https://www.github.com/googleapis/python-domains/compare/v0.4.0...v0.4.1) (2021-11-01)


### Bug Fixes

* **deps:** drop packaging dependency ([2375457](https://www.github.com/googleapis/python-domains/commit/2375457fc8772914f8689bdcfd132c15fb504d84))
* **deps:** require google-api-core >= 1.28.0 ([2375457](https://www.github.com/googleapis/python-domains/commit/2375457fc8772914f8689bdcfd132c15fb504d84))


### Documentation

* list oneofs in docstring ([2375457](https://www.github.com/googleapis/python-domains/commit/2375457fc8772914f8689bdcfd132c15fb504d84))

## [0.4.0](https://www.github.com/googleapis/python-domains/compare/v0.3.0...v0.4.0) (2021-10-21)


### Features

* add support for python 3.10 ([#74](https://www.github.com/googleapis/python-domains/issues/74)) ([320b3a0](https://www.github.com/googleapis/python-domains/commit/320b3a0ecc2ebb8ff1d1414a18d5d9f39dda1ae3))
* add v1 API, plus v1b1 methods for domain transfers ([#77](https://www.github.com/googleapis/python-domains/issues/77)) ([47434a1](https://www.github.com/googleapis/python-domains/commit/47434a15ae6205681209e668ddc358d325ac5f24))
* set v1 as the default import ([#79](https://www.github.com/googleapis/python-domains/issues/79)) ([4e2691e](https://www.github.com/googleapis/python-domains/commit/4e2691ee781d59c73fd9cb97b39dd59caac34329))


### Bug Fixes

* **deps:** require proto-plus 1.15.0 ([#81](https://www.github.com/googleapis/python-domains/issues/81)) ([1c72855](https://www.github.com/googleapis/python-domains/commit/1c72855510a51870342e2c3f039571283b7a4534))

## [0.3.0](https://www.github.com/googleapis/python-domains/compare/v0.2.3...v0.3.0) (2021-10-08)


### Features

* add context manager support in client ([#71](https://www.github.com/googleapis/python-domains/issues/71)) ([9b49d70](https://www.github.com/googleapis/python-domains/commit/9b49d7047d5a71899670d87dd522f8a83566e627))

## [0.2.3](https://www.github.com/googleapis/python-domains/compare/v0.2.2...v0.2.3) (2021-09-30)


### Bug Fixes

* improper types in pagers generation ([17d4bed](https://www.github.com/googleapis/python-domains/commit/17d4bed929328cfad16595e0c27d8cf67456f633))

## [0.2.2](https://www.github.com/googleapis/python-domains/compare/v0.2.1...v0.2.2) (2021-09-24)


### Bug Fixes

* add 'dict' annotation type to 'request' ([fa12c9b](https://www.github.com/googleapis/python-domains/commit/fa12c9b4f77bf43a41df5bb84e3a12c7c2b5a48f))

## [0.2.1](https://www.github.com/googleapis/python-domains/compare/v0.2.0...v0.2.1) (2021-07-28)


### Bug Fixes

* **deps:** pin 'google-{api,cloud}-core', 'google-auth' to allow 2.x versions ([#42](https://www.github.com/googleapis/python-domains/issues/42)) ([8c7a8cc](https://www.github.com/googleapis/python-domains/commit/8c7a8cc2923e6bf2cec6d6447ade420632d3c95a))
* enable self signed jwt for grpc ([#47](https://www.github.com/googleapis/python-domains/issues/47)) ([d4b8730](https://www.github.com/googleapis/python-domains/commit/d4b873068ca3d0f7fadc01beee2ddfcd4f4b381a))


### Documentation

* add Samples section to CONTRIBUTING.rst ([#43](https://www.github.com/googleapis/python-domains/issues/43)) ([2718d3b](https://www.github.com/googleapis/python-domains/commit/2718d3bbe90b019ed21437f16eafd036752beaf3))


### Miscellaneous Chores

* release as 0.2.1 ([#48](https://www.github.com/googleapis/python-domains/issues/48)) ([3567065](https://www.github.com/googleapis/python-domains/commit/35670650e12cfaa7f55156153db89bb421998688))

## [0.2.0](https://www.github.com/googleapis/python-domains/compare/v0.1.0...v0.2.0) (2021-07-01)


### Features

* add always_use_jwt_access ([#36](https://www.github.com/googleapis/python-domains/issues/36)) ([a7d1670](https://www.github.com/googleapis/python-domains/commit/a7d16704d5682c3fb17c7f0354a688871b1ba298))
* support self-signed JWT flow for service accounts ([4b24611](https://www.github.com/googleapis/python-domains/commit/4b246112d770cd4d4409b8a84a72f13713a59881))


### Bug Fixes

* add async client to %name_%version/init.py ([4b24611](https://www.github.com/googleapis/python-domains/commit/4b246112d770cd4d4409b8a84a72f13713a59881))
* **deps:** add packaging requirement ([#31](https://www.github.com/googleapis/python-domains/issues/31)) ([942b7da](https://www.github.com/googleapis/python-domains/commit/942b7dadaac43081a937eb993725d670df7519e4))
* disable always_use_jwt_access ([#39](https://www.github.com/googleapis/python-domains/issues/39)) ([7830b84](https://www.github.com/googleapis/python-domains/commit/7830b846538d3331f76cc7ca41f80b3c6f13ae45))
* exclude docs and tests from package ([#30](https://www.github.com/googleapis/python-domains/issues/30)) ([20ebc47](https://www.github.com/googleapis/python-domains/commit/20ebc4790a7ed3c0013b6ce2fa0baea760ac6b51))


### Documentation

* omit mention of Python 2.7 in 'CONTRIBUTING.rst' ([#1127](https://www.github.com/googleapis/python-domains/issues/1127)) ([#33](https://www.github.com/googleapis/python-domains/issues/33)) ([5b9e3d5](https://www.github.com/googleapis/python-domains/commit/5b9e3d5bacf94fda61f06a35125f80683f3ac7d7)), closes [#1126](https://www.github.com/googleapis/python-domains/issues/1126)

## 0.1.0 (2021-02-01)


### Features

* generate v1beta1 ([dfa1750](https://www.github.com/googleapis/python-domains/commit/dfa1750c955be72fdae1ae209ce37929e7558626))

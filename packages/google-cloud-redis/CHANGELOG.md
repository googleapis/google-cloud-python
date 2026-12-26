# Changelog

[PyPI History][1]

[1]: https://pypi.org/project/google-cloud-redis/#history

## [2.23.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.23.0...google-cloud-redis-v2.23.1) (2026-12-26)


### Documentation

* drop redundant Supported Python Versions section from generated READMEs ([#19658](https://github.com/googleapis/google-cloud-python/issues/19658)) ([f097684](https://github.com/googleapis/google-cloud-python/commit/f09768472b8e17ba917c4f1d8f6e1ea7da36e07d))

## [2.23.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.22.0...google-cloud-redis-v2.23.0) (2026-10-01)


### Features

* declare Python3.15 support ([8775794](https://github.com/googleapis/google-cloud-python/commit/8775794508e17150023c8e7152543410014458bf))

## [2.22.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.21.0...google-cloud-redis-v2.22.0) (2026-06-22)


### Features

* regenerate google-cloud-[o-r] packages ([#17075](https://github.com/googleapis/google-cloud-python/issues/17075)) ([f4bd018](https://github.com/googleapis/google-cloud-python/commit/f4bd0182d808ae73c3c6981e6ce3d565f78a6051))

## [2.21.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.20.0...google-cloud-redis-v2.21.0) (2026-03-26)


### Features

* Allow Protobuf 7.x ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* update image to us-central1-docker.pkg.dev/cloud-sdk-librarian-prod/images-prod/python-librarian-generator@sha256:f5426423676c75008c2135037e7b98f78cbb99f78b3c46fe043b6897be92d836 ([3654fe76d755dd8db62ece81d5770ec58b3624df](https://github.com/googleapis/google-cloud-python/commit/3654fe76d755dd8db62ece81d5770ec58b3624df))


### Bug Fixes

* Require Python 3.9 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Require google-api-core >= 2.11.0 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Improve type checking ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))

## [2.20.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.19.0...google-cloud-redis-v2.20.0) (2026-01-09)


### Features

* auto-enable mTLS when supported certificates are detected ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))
* check Python and dependency versions in generated GAPICs ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))

## [2.19.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.18.1...google-cloud-redis-v2.19.0) (2025-10-20)


### Features

* Add support for Python 3.14  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))


### Bug Fixes

* Deprecate credentials_file argument  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))

## [2.18.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.18.0...google-cloud-redis-v2.18.1) (2025-03-15)


### Bug Fixes

* [Many APIs] Allow Protobuf 6.x ([784a3ca](https://github.com/googleapis/google-cloud-python/commit/784a3ca7a180453320521753f5bce71de329d65c))
* remove setup.cfg configuration for creating universal wheels ([#13659](https://github.com/googleapis/google-cloud-python/issues/13659)) ([59bfd42](https://github.com/googleapis/google-cloud-python/commit/59bfd42cf8a2eaeed696a7504890bce5aae815ce))

## [2.18.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.17.0...google-cloud-redis-v2.18.0) (2025-02-18)


### Features

* Add REST Interceptors which support reading metadata ([c8e0760](https://github.com/googleapis/google-cloud-python/commit/c8e0760e8088950c62279335216ad1d17716ce59))
* Add support for reading selective GAPIC generation methods from service YAML ([c8e0760](https://github.com/googleapis/google-cloud-python/commit/c8e0760e8088950c62279335216ad1d17716ce59))

## [2.17.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.16.1...google-cloud-redis-v2.17.0) (2024-12-12)


### Features

* Add support for opt-in debug logging ([8e6b0cc](https://github.com/googleapis/google-cloud-python/commit/8e6b0cca8709ae8c7f0c722c5ebf0707358d3359))


### Bug Fixes

* Fix typing issue with gRPC metadata when key ends in -bin ([8e6b0cc](https://github.com/googleapis/google-cloud-python/commit/8e6b0cca8709ae8c7f0c722c5ebf0707358d3359))

## [2.16.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.16.0...google-cloud-redis-v2.16.1) (2024-11-11)


### Bug Fixes

* disable universe-domain validation  ([#13245](https://github.com/googleapis/google-cloud-python/issues/13245)) ([875f712](https://github.com/googleapis/google-cloud-python/commit/875f712265a36919409964f5ade218330f1d0147))

## [2.16.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.15.5...google-cloud-redis-v2.16.0) (2024-10-24)


### Features

* Add support for Python 3.13 ([#13209](https://github.com/googleapis/google-cloud-python/issues/13209)) ([5f2e30d](https://github.com/googleapis/google-cloud-python/commit/5f2e30d62eea6080f5707ee18755f2bb812ad00b))

## [2.15.5](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.15.4...google-cloud-redis-v2.15.5) (2024-07-30)


### Bug Fixes

* Retry and timeout values do not propagate in requests during pagination ([42c4d04](https://github.com/googleapis/google-cloud-python/commit/42c4d04ee1362ba0ed0f1b6a134ac8e409875b63))

## [2.15.4](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.15.3...google-cloud-redis-v2.15.4) (2024-07-08)


### Bug Fixes

* Allow Protobuf 5.x ([#12869](https://github.com/googleapis/google-cloud-python/issues/12869)) ([e42edbc](https://github.com/googleapis/google-cloud-python/commit/e42edbcf7f4d8ed66b6645c96a01c55fb8cd7666))

## [2.15.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.15.2...google-cloud-redis-v2.15.3) (2024-03-05)


### Bug Fixes

* **deps:** Exclude google-auth 2.24.0 and 2.25.0 ([#12387](https://github.com/googleapis/google-cloud-python/issues/12387)) ([12ce658](https://github.com/googleapis/google-cloud-python/commit/12ce658210f148eb93d9ff501568fb6f88e77f18))

## [2.15.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.15.1...google-cloud-redis-v2.15.2) (2024-02-22)


### Bug Fixes

* **deps:** [Many APIs] Require `google-api-core&gt;=1.34.1` ([#12309](https://github.com/googleapis/google-cloud-python/issues/12309)) ([c23398a](https://github.com/googleapis/google-cloud-python/commit/c23398a48d23d48e7f96971dd504ff184841666b))
* fix ValueError in test__validate_universe_domain ([89c1b05](https://github.com/googleapis/google-cloud-python/commit/89c1b054f321b90ab4eed0139a3a2a79c369730d))

## [2.15.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.15.0...google-cloud-redis-v2.15.1) (2024-02-06)


### Bug Fixes

* Add google-auth as a direct dependency ([9e8d039](https://github.com/googleapis/google-cloud-python/commit/9e8d0399c488cb5125d3144ad4a8e25794c123fb))
* Add staticmethod decorator to `_get_client_cert_source` and `_get_api_endpoint` ([9e8d039](https://github.com/googleapis/google-cloud-python/commit/9e8d0399c488cb5125d3144ad4a8e25794c123fb))
* Resolve AttributeError 'Credentials' object has no attribute 'universe_domain' ([9e8d039](https://github.com/googleapis/google-cloud-python/commit/9e8d0399c488cb5125d3144ad4a8e25794c123fb))

## [2.15.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.14.0...google-cloud-redis-v2.15.0) (2024-02-01)


### Features

* Allow users to explicitly configure universe domain ([4368029](https://github.com/googleapis/google-cloud-python/commit/436802904bfdafa7e90f94b128813506525e1605))

## [2.14.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.13.2...google-cloud-redis-v2.14.0) (2023-12-07)


### Features

* Add support for python 3.12 ([e9655df](https://github.com/googleapis/google-cloud-python/commit/e9655dff9f393bf3382c668ea2a31dd3332ed192))
* Introduce compatibility with native namespace packages ([e9655df](https://github.com/googleapis/google-cloud-python/commit/e9655dff9f393bf3382c668ea2a31dd3332ed192))


### Bug Fixes

* Require proto-plus &gt;= 1.22.3 ([e9655df](https://github.com/googleapis/google-cloud-python/commit/e9655dff9f393bf3382c668ea2a31dd3332ed192))
* Use `retry_async` instead of `retry` in async client ([e9655df](https://github.com/googleapis/google-cloud-python/commit/e9655dff9f393bf3382c668ea2a31dd3332ed192))

## [2.13.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.13.1...google-cloud-redis-v2.13.2) (2023-09-19)


### Documentation

* Minor formatting ([025219f](https://github.com/googleapis/google-cloud-python/commit/025219f5c04803651e20eae4c0186b87608f4db4))

## [2.13.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-redis-v2.13.0...google-cloud-redis-v2.13.1) (2023-07-05)


### Bug Fixes

* Add async context manager return types ([#11448](https://github.com/googleapis/google-cloud-python/issues/11448)) ([4d2c35a](https://github.com/googleapis/google-cloud-python/commit/4d2c35a1cd0b68b6d481d5611ff820451273e859))

## [2.13.0](https://github.com/googleapis/python-redis/compare/v2.12.1...v2.13.0) (2023-05-25)


### Features

* Add CMEK key field ([1c47bee](https://github.com/googleapis/python-redis/commit/1c47bee962fafb6f4b9be49db31a82e737ab9458))
* Add persistence support ([1c47bee](https://github.com/googleapis/python-redis/commit/1c47bee962fafb6f4b9be49db31a82e737ab9458))
* Add self service update maintenance version support ([1c47bee](https://github.com/googleapis/python-redis/commit/1c47bee962fafb6f4b9be49db31a82e737ab9458))
* Add suspension_reasons field ([1c47bee](https://github.com/googleapis/python-redis/commit/1c47bee962fafb6f4b9be49db31a82e737ab9458))

## [2.12.1](https://github.com/googleapis/python-redis/compare/v2.12.0...v2.12.1) (2023-03-23)


### Documentation

* Fix formatting of request arg in docstring ([#255](https://github.com/googleapis/python-redis/issues/255)) ([7586aa5](https://github.com/googleapis/python-redis/commit/7586aa5d4c1ee9397f3a2a57f443facfbab621c2))

## [2.12.0](https://github.com/googleapis/python-redis/compare/v2.11.1...v2.12.0) (2023-02-28)


### Features

* Enable "rest" transport in Python for services supporting numeric enums ([#251](https://github.com/googleapis/python-redis/issues/251)) ([6d3c767](https://github.com/googleapis/python-redis/commit/6d3c767114b59173b2966aaaa9a4570efda99c7c))

## [2.11.1](https://github.com/googleapis/python-redis/compare/v2.11.0...v2.11.1) (2023-01-20)


### Bug Fixes

* Add context manager return types ([650c291](https://github.com/googleapis/python-redis/commit/650c29190fff3e1053328cf38a9a61920dafbc49))


### Documentation

* Add documentation for enums ([650c291](https://github.com/googleapis/python-redis/commit/650c29190fff3e1053328cf38a9a61920dafbc49))

## [2.11.0](https://github.com/googleapis/python-redis/compare/v2.10.0...v2.11.0) (2023-01-10)


### Features

* Add support for python 3.11 ([#242](https://github.com/googleapis/python-redis/issues/242)) ([052d0f3](https://github.com/googleapis/python-redis/commit/052d0f3039634ec597e9ef9bc52fdba1a54ff0d2))

## [2.10.0](https://github.com/googleapis/python-redis/compare/v2.9.3...v2.10.0) (2022-12-08)


### Features

* add support for `google.cloud.redis.__version__` ([6572d29](https://github.com/googleapis/python-redis/commit/6572d29699ccf8889c5fd395f50001931edf9c0c))
* Add typing to proto.Message based class attributes ([6572d29](https://github.com/googleapis/python-redis/commit/6572d29699ccf8889c5fd395f50001931edf9c0c))


### Bug Fixes

* Add dict typing for client_options ([6572d29](https://github.com/googleapis/python-redis/commit/6572d29699ccf8889c5fd395f50001931edf9c0c))
* **deps:** Require google-api-core &gt;=1.34.0, >=2.11.0  ([f9d3238](https://github.com/googleapis/python-redis/commit/f9d323840bb684057ea66664a9dc469a175902e8))
* Drop usage of pkg_resources ([f9d3238](https://github.com/googleapis/python-redis/commit/f9d323840bb684057ea66664a9dc469a175902e8))
* Fix timeout default values ([f9d3238](https://github.com/googleapis/python-redis/commit/f9d323840bb684057ea66664a9dc469a175902e8))


### Documentation

* **samples:** Snippetgen handling of repeated enum field ([6572d29](https://github.com/googleapis/python-redis/commit/6572d29699ccf8889c5fd395f50001931edf9c0c))
* **samples:** Snippetgen should call await on the operation coroutine before calling result ([f9d3238](https://github.com/googleapis/python-redis/commit/f9d323840bb684057ea66664a9dc469a175902e8))

## [2.9.3](https://github.com/googleapis/python-redis/compare/v2.9.2...v2.9.3) (2022-10-07)


### Bug Fixes

* **deps:** Allow protobuf 3.19.5 ([#232](https://github.com/googleapis/python-redis/issues/232)) ([ba28603](https://github.com/googleapis/python-redis/commit/ba286039f3735d6990b3cc43320950acf804f353))

## [2.9.2](https://github.com/googleapis/python-redis/compare/v2.9.1...v2.9.2) (2022-10-03)


### Bug Fixes

* **deps:** Require protobuf >= 3.20.2 ([#230](https://github.com/googleapis/python-redis/issues/230)) ([e1b59a4](https://github.com/googleapis/python-redis/commit/e1b59a4ee4474e83af959d3c872ee1fa0893cbc2))

## [2.9.1](https://github.com/googleapis/python-redis/compare/v2.9.0...v2.9.1) (2022-08-11)


### Bug Fixes

* **deps:** allow protobuf < 5.0.0 ([#216](https://github.com/googleapis/python-redis/issues/216)) ([1fccb35](https://github.com/googleapis/python-redis/commit/1fccb358110ddf0c565d7be32c2ebf39a6949ce7))
* **deps:** require proto-plus >= 1.22.0 ([1fccb35](https://github.com/googleapis/python-redis/commit/1fccb358110ddf0c565d7be32c2ebf39a6949ce7))

## [2.9.0](https://github.com/googleapis/python-redis/compare/v2.8.1...v2.9.0) (2022-07-13)


### Features

* add audience parameter ([0bc27ec](https://github.com/googleapis/python-redis/commit/0bc27ece4d5c5d41807d6438e159dbe663dbc377))


### Bug Fixes

* **deps:** require google-api-core>=1.32.0,>=2.8.0 ([#210](https://github.com/googleapis/python-redis/issues/210)) ([74a944f](https://github.com/googleapis/python-redis/commit/74a944f94044a03da6cc0a8e3a304033fd51f749))
* require python 3.7+ ([#208](https://github.com/googleapis/python-redis/issues/208)) ([668735f](https://github.com/googleapis/python-redis/commit/668735f784949ac569d176825be3502ccc9a46ff))

## [2.8.1](https://github.com/googleapis/python-redis/compare/v2.8.0...v2.8.1) (2022-06-06)


### Bug Fixes

* **deps:** require protobuf <4.0.0dev ([#195](https://github.com/googleapis/python-redis/issues/195)) ([b764fa8](https://github.com/googleapis/python-redis/commit/b764fa8920614f52e5fdc39719c44e8685f64d5f))


### Documentation

* fix changelog header to consistent size ([#196](https://github.com/googleapis/python-redis/issues/196)) ([6939feb](https://github.com/googleapis/python-redis/commit/6939feb6850a953de3133ea91f0117ba0fff88f1))

## [2.8.0](https://github.com/googleapis/python-redis/compare/v2.7.1...v2.8.0) (2022-03-15)


### Features

* add secondary_ip_range field ([d08e3b5](https://github.com/googleapis/python-redis/commit/d08e3b5c7c6c635b7dc7277b0a455b088e94dd19))
* add support for AUTH functionality ([d08e3b5](https://github.com/googleapis/python-redis/commit/d08e3b5c7c6c635b7dc7277b0a455b088e94dd19))
* add support for TLS functionality ([d08e3b5](https://github.com/googleapis/python-redis/commit/d08e3b5c7c6c635b7dc7277b0a455b088e94dd19))
* add Support Maintenance Window ([#172](https://github.com/googleapis/python-redis/issues/172)) ([d08e3b5](https://github.com/googleapis/python-redis/commit/d08e3b5c7c6c635b7dc7277b0a455b088e94dd19))

## [2.7.1](https://github.com/googleapis/python-redis/compare/v2.7.0...v2.7.1) (2022-03-05)


### Bug Fixes

* **deps:** require google-api-core>=1.31.5, >=2.3.2 ([#168](https://github.com/googleapis/python-redis/issues/168)) ([2fd9d9e](https://github.com/googleapis/python-redis/commit/2fd9d9e44b80ae9b8d66c5eb413a04c4e9a92792))
* **deps:** require proto-plus>=1.15.0 ([2fd9d9e](https://github.com/googleapis/python-redis/commit/2fd9d9e44b80ae9b8d66c5eb413a04c4e9a92792))

## [2.7.0](https://github.com/googleapis/python-redis/compare/v2.6.0...v2.7.0) (2022-02-24)


### Features

* add secondary_ip_range field ([#157](https://github.com/googleapis/python-redis/issues/157)) ([dd310d5](https://github.com/googleapis/python-redis/commit/dd310d56b6b92fecae5bc537161fd8057d82b5b5))

## [2.6.0](https://github.com/googleapis/python-redis/compare/v2.5.1...v2.6.0) (2022-02-03)


### Features

* add api key support ([#151](https://github.com/googleapis/python-redis/issues/151)) ([044d0b5](https://github.com/googleapis/python-redis/commit/044d0b577b83408e3c724817b790ff2f767be103))
* add automated RDB, also known as persistence ([#153](https://github.com/googleapis/python-redis/issues/153)) ([30d3fc6](https://github.com/googleapis/python-redis/commit/30d3fc6bb0324cba1509141bd1679850f9bda0e4))


### Bug Fixes

* resolve DuplicateCredentialArgs error when using credentials_file ([73a5057](https://github.com/googleapis/python-redis/commit/73a50579622e3f780cbb457a08c20402698d1b63))

## [2.5.1](https://github.com/googleapis/python-redis/compare/v2.5.0...v2.5.1) (2022-01-14)


### Bug Fixes

* Add missing fields for TLS and Maintenance Window features ([#147](https://github.com/googleapis/python-redis/issues/147)) ([f04a02e](https://github.com/googleapis/python-redis/commit/f04a02e81a8a449bdcf07f5725778425242fe16e))

## [2.5.0](https://www.github.com/googleapis/python-redis/compare/v2.4.1...v2.5.0) (2021-11-09)


### Features

* **v1beta1:** Support Multiple Read Replicas when creating Instance ([#136](https://www.github.com/googleapis/python-redis/issues/136)) ([d7146eb](https://www.github.com/googleapis/python-redis/commit/d7146eb1ed826bcd1f2bb29b4de4793ff3105573))
* **v1:** Support Multiple Read Replicas when creating Instance ([#135](https://www.github.com/googleapis/python-redis/issues/135)) ([27dfdca](https://www.github.com/googleapis/python-redis/commit/27dfdcab82c091d77f40542e6393a0a3f466bcb0))

## [2.4.1](https://www.github.com/googleapis/python-redis/compare/v2.4.0...v2.4.1) (2021-11-01)


### Bug Fixes

* **deps:** drop packaging dependency ([2069ea6](https://www.github.com/googleapis/python-redis/commit/2069ea6ff1dd200a9b3162fe892f425e36da1aff))
* **deps:** require google-api-core >= 1.28.0 ([2069ea6](https://www.github.com/googleapis/python-redis/commit/2069ea6ff1dd200a9b3162fe892f425e36da1aff))


### Documentation

* list oneofs in docstring ([2069ea6](https://www.github.com/googleapis/python-redis/commit/2069ea6ff1dd200a9b3162fe892f425e36da1aff))

## [2.4.0](https://www.github.com/googleapis/python-redis/compare/v2.3.0...v2.4.0) (2021-10-14)


### Features

* add support for python 3.10 ([#127](https://www.github.com/googleapis/python-redis/issues/127)) ([1b53f97](https://www.github.com/googleapis/python-redis/commit/1b53f97810a19a87d2c2a51dac855e73c5888da5))

## [2.3.0](https://www.github.com/googleapis/python-redis/compare/v2.2.4...v2.3.0) (2021-10-08)


### Features

* add context manager support in client ([#123](https://www.github.com/googleapis/python-redis/issues/123)) ([4324911](https://www.github.com/googleapis/python-redis/commit/4324911a80baaaa96065e735631bd6c446075f5c))

## [2.2.4](https://www.github.com/googleapis/python-redis/compare/v2.2.3...v2.2.4) (2021-09-30)


### Bug Fixes

* improper types in pagers generation ([7b93deb](https://www.github.com/googleapis/python-redis/commit/7b93debcc36cdb60bf8c17808aa1a05bad4695f6))

## [2.2.3](https://www.github.com/googleapis/python-redis/compare/v2.2.2...v2.2.3) (2021-09-24)


### Bug Fixes

* add 'dict' annotation type to 'request' ([cf0a714](https://www.github.com/googleapis/python-redis/commit/cf0a71406dfa86909099fc26553f7bf74d4d23e1))

## [2.2.2](https://www.github.com/googleapis/python-redis/compare/v2.2.1...v2.2.2) (2021-07-28)


### Bug Fixes

* enable self signed jwt for grpc ([#102](https://www.github.com/googleapis/python-redis/issues/102)) ([dd8b006](https://www.github.com/googleapis/python-redis/commit/dd8b0069075ee4aea18efef67f36ce045345684a))


### Documentation

* add Samples section to CONTRIBUTING.rst ([#98](https://www.github.com/googleapis/python-redis/issues/98)) ([923f6dc](https://www.github.com/googleapis/python-redis/commit/923f6dc6497f826f80d11a4a35e5cd26b5755eac))


### Miscellaneous Chores

* release as 2.2.2 ([#103](https://www.github.com/googleapis/python-redis/issues/103)) ([6fad3b8](https://www.github.com/googleapis/python-redis/commit/6fad3b878a9e58269e5d513424ae0a36763677f8))

## [2.2.1](https://www.github.com/googleapis/python-redis/compare/v2.2.0...v2.2.1) (2021-07-20)


### Bug Fixes

* **deps:** pin 'google-{api,cloud}-core', 'google-auth' to allow 2.x versions ([#97](https://www.github.com/googleapis/python-redis/issues/97)) ([5fcec51](https://www.github.com/googleapis/python-redis/commit/5fcec51612b8a22ceb7e121e23b9a29ece60b130))

## [2.2.0](https://www.github.com/googleapis/python-redis/compare/v2.1.1...v2.2.0) (2021-07-01)


### Features

* add always_use_jwt_access ([#88](https://www.github.com/googleapis/python-redis/issues/88)) ([223cac0](https://www.github.com/googleapis/python-redis/commit/223cac02e172a6fe2bdee207d3b9e1973015e58c))


### Bug Fixes

* disable always_use_jwt_access ([#92](https://www.github.com/googleapis/python-redis/issues/92)) ([1f0b236](https://www.github.com/googleapis/python-redis/commit/1f0b23654a007ee62fa24fb85ba85362e9fdc9d8))


### Documentation

* omit mention of Python 2.7 in 'CONTRIBUTING.rst' ([#1127](https://www.github.com/googleapis/python-redis/issues/1127)) ([#83](https://www.github.com/googleapis/python-redis/issues/83)) ([3a64290](https://www.github.com/googleapis/python-redis/commit/3a642900cb9b0ab6fc2dd143c1ccac6a34b30209))

## [2.1.1](https://www.github.com/googleapis/python-redis/compare/v2.1.0...v2.1.1) (2021-05-28)


### Bug Fixes

* **deps:** add packaging requirement ([#76](https://www.github.com/googleapis/python-redis/issues/76)) ([7d53117](https://www.github.com/googleapis/python-redis/commit/7d53117aa37a3a9e878cad76ed1b48ec6200b7b1))
* remove libcst from requirements ([#54](https://www.github.com/googleapis/python-redis/issues/54)) ([6a10fff](https://www.github.com/googleapis/python-redis/commit/6a10fff85baceff2061807f43350fd0a7235dcac))

## [2.1.0](https://www.github.com/googleapis/python-redis/compare/v2.0.0...v2.1.0) (2021-01-29)


### Features

* add common resource helpers; expose client transport; remove send/recv gRPC limits ([#38](https://www.github.com/googleapis/python-redis/issues/38)) ([f3f1a86](https://www.github.com/googleapis/python-redis/commit/f3f1a86a2f14ceeaf22362387b397d9b3f880684))

## [2.0.0](https://www.github.com/googleapis/python-redis/compare/v1.0.0...v2.0.0) (2020-09-14)


### ⚠ BREAKING CHANGES

* migrate to microgen (#30)

### Features

* migrate to microgen ([#30](https://www.github.com/googleapis/python-redis/issues/30)) ([a17c1a8](https://www.github.com/googleapis/python-redis/commit/a17c1a840e10ccde25df8d4305b48997e37acd51))


### Bug Fixes

* update retry config ([#24](https://www.github.com/googleapis/python-redis/issues/24)) ([0b3f2c0](https://www.github.com/googleapis/python-redis/commit/0b3f2c075728a6ec4d5d503d010de229ed1ef725))


### Documentation

* add multiprocessing note (via synth) ([#17](https://www.github.com/googleapis/python-redis/issues/17)) ([fb04673](https://www.github.com/googleapis/python-redis/commit/fb046731d325132654ce91cb5513870befd7eec4))

## [1.0.0](https://www.github.com/googleapis/python-redis/compare/v0.4.0...v1.0.0) (2020-05-12)


### Features

* set release_status to production/stable ([#11](https://www.github.com/googleapis/python-redis/issues/11)) ([effc368](https://www.github.com/googleapis/python-redis/commit/effc368f6904cb6321ec9a8100460a0df36132ab))

## [0.4.0](https://www.github.com/googleapis/python-redis/compare/v0.3.0...v0.4.0) (2020-02-12)


### Features

* **redis:** undeprecate resource name helper methods, add 2.7 deprecation warning (via synth) ([#10049](https://www.github.com/googleapis/python-redis/issues/10049)) ([b8a8c24](https://www.github.com/googleapis/python-redis/commit/b8a8c242c3f8f91b4615190006f5a2da720c8f40))
* add ConnectMode and upgrade_instance ([#5](https://www.github.com/googleapis/python-redis/issues/5)) ([e55220b](https://www.github.com/googleapis/python-redis/commit/e55220b5c189bc96589abac492a490d1d99b53ff))


### Bug Fixes

* **redis:** deprecate resource name helper methods (via synth) ([#9840](https://www.github.com/googleapis/python-redis/issues/9840)) ([75342ef](https://www.github.com/googleapis/python-redis/commit/75342ef43750ec5709694ac39306e5747e01fcdc))

## 0.3.0

07-24-2019 17:15 PDT


### Implementation Changes
- Allow kwargs to be passed to create_channel (via synth). ([#8400](https://github.com/googleapis/google-cloud-python/pull/8400))
- Remove classifier for Python 3.4 for end-of-life. ([#7535](https://github.com/googleapis/google-cloud-python/pull/7535))
- Remove unused message exports. ([#7272](https://github.com/googleapis/google-cloud-python/pull/7272))
- Protoc-generated serialization update. ([#7092](https://github.com/googleapis/google-cloud-python/pull/7092))
- Pick up stub docstring fix in GAPIC generator. ([#6979](https://github.com/googleapis/google-cloud-python/pull/6979))

### New Features
- Add 'client_options' support, update list method docstrings (via synth). ([#8519](https://github.com/googleapis/google-cloud-python/pull/8519))
- Add 'import_instance' / 'export_instance' support (via synth). ([#8220](https://github.com/googleapis/google-cloud-python/pull/8220))
- Remove v1 'import_instance' / 'export_instance'; add v1beta1 'failover_instance' (via synth). ([#7937](https://github.com/googleapis/google-cloud-python/pull/7937))
- Add support for instance import / export / failover (via synth). ([#7423](https://github.com/googleapis/google-cloud-python/pull/7423))

### Dependencies
- Bump minimum version for google-api-core to 1.14.0. ([#8709](https://github.com/googleapis/google-cloud-python/pull/8709))
- Pin black version (via synth). ([#8592](https://github.com/googleapis/google-cloud-python/pull/8592))

### Documentation
- Link to googleapis.dev documentation in READMEs. ([#8705](https://github.com/googleapis/google-cloud-python/pull/8705))
- Add compatibility check badges to READMEs. ([#8288](https://github.com/googleapis/google-cloud-python/pull/8288))
- Updated client library documentation URLs. ([#7307](https://github.com/googleapis/google-cloud-python/pull/7307))
- Update year: 2018 -> 2019. ([#7154](https://github.com/googleapis/google-cloud-python/pull/7154))

### Internal / Testing Changes
- Add docs job to publish to googleapis.dev. ([#8464](https://github.com/googleapis/google-cloud-python/pull/8464))
- Declare encoding as utf-8 in pb2 files (via synth). ([#8360](https://github.com/googleapis/google-cloud-python/pull/8360))
- Add disclaimer to auto-generated template files (via synth).  ([#8324](https://github.com/googleapis/google-cloud-python/pull/8324))
- Suppress checking 'cov-fail-under' in nox default session (via synth). ([#8249](https://github.com/googleapis/google-cloud-python/pull/8249))
- Fix coverage in 'types.py' (via synth). ([#8161](https://github.com/googleapis/google-cloud-python/pull/8161))
- Blacken noxfile.py, setup.py (via synth). ([#8129](https://github.com/googleapis/google-cloud-python/pull/8129))
- Add empty lines (via synth). ([#8068](https://github.com/googleapis/google-cloud-python/pull/8068))
- Finsh setup for 'docs' session in nox. ([#8101](https://github.com/googleapis/google-cloud-python/pull/8101))
- Use alabaster theme everwhere. ([#8021](https://github.com/googleapis/google-cloud-python/pull/8021))
- Copy lintified proto files (via synth).
- Add clarifying comment to blacken nox target. ([#7400](https://github.com/googleapis/google-cloud-python/pull/7400))
- Copy proto files alongside protoc versions.
- Add protos as an artifact to library ([#7205](https://github.com/googleapis/google-cloud-python/pull/7205))

## 0.2.1

12-18-2018 09:40 PST


### Implementation Changes
- Import `iam.policy` from `google.api_core`. ([#6741](https://github.com/googleapis/google-cloud-python/pull/6741))
- Pick up fixes to GAPIC generator. ([#6504](https://github.com/googleapis/google-cloud-python/pull/6504))
- Assorted synth fixups / cleanups ([#6400](https://github.com/googleapis/google-cloud-python/pull/6400))
- Fix `client_info` bug, update docstrings. ([#6419](https://github.com/googleapis/google-cloud-python/pull/6419))
- Re-generate library using redis/synth.py ([#6016](https://github.com/googleapis/google-cloud-python/pull/6016))
- Re-generate library using redis/synth.py ([#5993](https://github.com/googleapis/google-cloud-python/pull/5993))

### Dependencies
- Bump minimum `api_core` version for all GAPIC libs to 1.4.1. ([#6391](https://github.com/googleapis/google-cloud-python/pull/6391))

### Documentation
- Document Python 2 deprecation ([#6910](https://github.com/googleapis/google-cloud-python/pull/6910))
- Normalize use of support level badges ([#6159](https://github.com/googleapis/google-cloud-python/pull/6159))

### Internal / Testing Changes
- Add baseline for synth.metadata
- Update noxfile.
- Blacken all gen'd libs ([#6792](https://github.com/googleapis/google-cloud-python/pull/6792))
- Omit local deps ([#6701](https://github.com/googleapis/google-cloud-python/pull/6701))
- Run black at end of synth.py ([#6698](https://github.com/googleapis/google-cloud-python/pull/6698))
- Run Black on Generated libraries ([#6666](https://github.com/googleapis/google-cloud-python/pull/6666))
- Add templates for flake8, coveragerc, noxfile, and black. ([#6642](https://github.com/googleapis/google-cloud-python/pull/6642))
- Don't synth 'README.rst'. ([#6262](https://github.com/googleapis/google-cloud-python/pull/6262))
- Add / fix badges for PyPI / versions. ([#6158](https://github.com/googleapis/google-cloud-python/pull/6158))
- Use new Nox ([#6175](https://github.com/googleapis/google-cloud-python/pull/6175))

## 0.2.0

### New Features

- Add the v1 API client library. ([#5945](https://github.com/GoogleCloudPlatform/google-cloud-python/pull/5945))

### Documentation

- Docs: Replace links to '/stable/' with '/latest/'. ([#5901](https://github.com/GoogleCloudPlatform/google-cloud-python/pull/5901))
- Redis: Fix README.md links ([#5745](https://github.com/GoogleCloudPlatform/google-cloud-python/pull/5745))
- Add redis documentation to main index.rst ([#5405](https://github.com/GoogleCloudPlatform/google-cloud-python/pull/5405))

### Internal / Testing Changes

- Nox: use inplace installs ([#5865](https://github.com/GoogleCloudPlatform/google-cloud-python/pull/5865))
- Avoid overwriting '__module__' of messages from shared modules. ([#5364](https://github.com/GoogleCloudPlatform/google-cloud-python/pull/5364))
- Unit tests require grpcio. ([#5363](https://github.com/GoogleCloudPlatform/google-cloud-python/pull/5363))

## 0.1.0

### New Features
Initial version of Redis client library v1beta1.

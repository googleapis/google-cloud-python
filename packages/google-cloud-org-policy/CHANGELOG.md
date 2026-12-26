# Changelog

[PyPI History][1]

[1]: https://pypi.org/project/google-cloud-org-policy/#history

## [1.19.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-org-policy-v1.19.0...google-cloud-org-policy-v1.19.1) (2026-12-26)


### Documentation

* drop redundant Supported Python Versions section from generated READMEs ([#19658](https://github.com/googleapis/google-cloud-python/issues/19658)) ([f097684](https://github.com/googleapis/google-cloud-python/commit/f09768472b8e17ba917c4f1d8f6e1ea7da36e07d))

## [1.19.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-org-policy-v1.18.0...google-cloud-org-policy-v1.19.0) (2026-10-01)


### Features

* declare Python3.15 support ([8775794](https://github.com/googleapis/google-cloud-python/commit/8775794508e17150023c8e7152543410014458bf))

## [1.18.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-org-policy-v1.17.0...google-cloud-org-policy-v1.18.0) (2026-06-22)


### Features

* regenerate google-cloud-[o-r] packages ([#17075](https://github.com/googleapis/google-cloud-python/issues/17075)) ([f4bd018](https://github.com/googleapis/google-cloud-python/commit/f4bd0182d808ae73c3c6981e6ce3d565f78a6051))

## [1.17.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-org-policy-v1.16.1...google-cloud-org-policy-v1.17.0) (2026-03-26)


### Features

* Allow Protobuf 7.x ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* update image to us-central1-docker.pkg.dev/cloud-sdk-librarian-prod/images-prod/python-librarian-generator@sha256:f5426423676c75008c2135037e7b98f78cbb99f78b3c46fe043b6897be92d836 ([3654fe76d755dd8db62ece81d5770ec58b3624df](https://github.com/googleapis/google-cloud-python/commit/3654fe76d755dd8db62ece81d5770ec58b3624df))


### Bug Fixes

* Require Python 3.9 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Require google-api-core >= 2.11.0 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Improve type checking ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))

## [1.16.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-org-policy-v1.16.0...google-cloud-org-policy-v1.16.1) (2026-02-05)


### Bug Fixes

* fix mypy errors (#15494) ([1f4c2862d77afa893f7a968af57e7adf54d49d0e](https://github.com/googleapis/google-cloud-python/commit/1f4c2862d77afa893f7a968af57e7adf54d49d0e))

## [1.16.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-org-policy-v1.15.0...google-cloud-org-policy-v1.16.0) (2026-01-08)


### Features

* auto-enable mTLS when supported certificates are detected ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))
* check Python and dependency versions in generated GAPICs ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))

## [1.15.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-org-policy-v1.14.0...google-cloud-org-policy-v1.15.0) (2025-10-20)


### Features

* Add support for Python 3.14  ([a925caeb1fffce7e8554fb6b5437c98fa5168754](https://github.com/googleapis/google-cloud-python/commit/a925caeb1fffce7e8554fb6b5437c98fa5168754))


### Bug Fixes

* Deprecate credentials_file argument  ([a925caeb1fffce7e8554fb6b5437c98fa5168754](https://github.com/googleapis/google-cloud-python/commit/a925caeb1fffce7e8554fb6b5437c98fa5168754))

## [1.14.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-org-policy-v1.13.1...google-cloud-org-policy-v1.14.0) (2025-04-17)


### Features

* Add managed constraints new fields (e.g. parameter) ([#13801](https://github.com/googleapis/google-cloud-python/issues/13801)) ([ba8fd2e](https://github.com/googleapis/google-cloud-python/commit/ba8fd2e21566c0beef174e7f180a58d3ae9e7973))


### Documentation

* updated comments ([ba8fd2e](https://github.com/googleapis/google-cloud-python/commit/ba8fd2e21566c0beef174e7f180a58d3ae9e7973))

## [1.13.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-org-policy-v1.13.0...google-cloud-org-policy-v1.13.1) (2025-03-15)


### Bug Fixes

* [Many APIs] Allow Protobuf 6.x ([7295cbb](https://github.com/googleapis/google-cloud-python/commit/7295cbb7c3122eeff1042c3c543bfc9b8b3ca913))
* remove setup.cfg configuration for creating universal wheels ([#13659](https://github.com/googleapis/google-cloud-python/issues/13659)) ([59bfd42](https://github.com/googleapis/google-cloud-python/commit/59bfd42cf8a2eaeed696a7504890bce5aae815ce))

## [1.13.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-org-policy-v1.12.0...google-cloud-org-policy-v1.13.0) (2025-02-12)


### Features

* Add REST Interceptors which support reading metadata ([a0910dd](https://github.com/googleapis/google-cloud-python/commit/a0910dd51541d238bc5fcf10159066ddfd928579))
* Add support for reading selective GAPIC generation methods from service YAML ([a0910dd](https://github.com/googleapis/google-cloud-python/commit/a0910dd51541d238bc5fcf10159066ddfd928579))

## [1.12.0](https://github.com/googleapis/python-org-policy/compare/v1.11.1...v1.12.0) (2024-12-27)


### Features

* Add support for opt-in debug logging ([c000d74](https://github.com/googleapis/python-org-policy/commit/c000d7444601c5e19ac4da080e12c41c3eaa5f80))
* Add support for Python 3.13 ([#315](https://github.com/googleapis/python-org-policy/issues/315)) ([2b6bd80](https://github.com/googleapis/python-org-policy/commit/2b6bd80895b85d48e875b74b2b6369374299fdd5))


### Bug Fixes

* Fix typing issue with gRPC metadata when key ends in -bin ([c000d74](https://github.com/googleapis/python-org-policy/commit/c000d7444601c5e19ac4da080e12c41c3eaa5f80))

## [1.11.1](https://github.com/googleapis/python-org-policy/compare/v1.11.0...v1.11.1) (2024-08-13)


### Bug Fixes

* **deps:** Require protobuf&gt;=3.20.2, protobuf&lt;6 ([078feca](https://github.com/googleapis/python-org-policy/commit/078fecaf4fe644de2cbdaccff35da3055e306696))
* Regenerate pb2 files for compatibility with protobuf 5.x ([078feca](https://github.com/googleapis/python-org-policy/commit/078fecaf4fe644de2cbdaccff35da3055e306696))
* Retry and timeout values do not propagate in requests during pagination ([8820e49](https://github.com/googleapis/python-org-policy/commit/8820e49bfb80f5a1d482e943dc2684f7092b67f4))

## [1.11.0](https://github.com/googleapis/python-org-policy/compare/v1.10.0...v1.11.0) (2024-03-28)


### Features

* Allow users to explicitly configure universe domain ([f3677cc](https://github.com/googleapis/python-org-policy/commit/f3677cc8fb6ec693e5d0965155a090d393c5eca2))


### Bug Fixes

* Add google-auth as a direct dependency ([f3677cc](https://github.com/googleapis/python-org-policy/commit/f3677cc8fb6ec693e5d0965155a090d393c5eca2))
* Add staticmethod decorator to methods ([f3677cc](https://github.com/googleapis/python-org-policy/commit/f3677cc8fb6ec693e5d0965155a090d393c5eca2))
* **deps:** Require google-api-core&gt;=1.34.1 ([f3677cc](https://github.com/googleapis/python-org-policy/commit/f3677cc8fb6ec693e5d0965155a090d393c5eca2))
* Resolve AttributeError 'Credentials' object has no attribute 'universe_domain' ([f3677cc](https://github.com/googleapis/python-org-policy/commit/f3677cc8fb6ec693e5d0965155a090d393c5eca2))
* Resolve issue with missing import for certain enums in `**/types/…` ([f3677cc](https://github.com/googleapis/python-org-policy/commit/f3677cc8fb6ec693e5d0965155a090d393c5eca2))

## [1.10.0](https://github.com/googleapis/python-org-policy/compare/v1.9.0...v1.10.0) (2023-12-16)


### Features

* Add custom constraints CRUD APIs, proper etag support in Org Policy Update/Delete API ([#257](https://github.com/googleapis/python-org-policy/issues/257)) ([4419e5f](https://github.com/googleapis/python-org-policy/commit/4419e5fc292e9a89f8f468a7db038a9bf62ad35e))

## [1.9.0](https://github.com/googleapis/python-org-policy/compare/v1.8.3...v1.9.0) (2023-12-07)


### Features

* Add support for Python 3.12 ([#242](https://github.com/googleapis/python-org-policy/issues/242)) ([400b684](https://github.com/googleapis/python-org-policy/commit/400b6843a6cc929ad9f22d79ad34acb172ca92fe))
* Introduce compatibility with native namespace packages ([#241](https://github.com/googleapis/python-org-policy/issues/241)) ([bac1c15](https://github.com/googleapis/python-org-policy/commit/bac1c150be981f6275ef3717187fcac4aba55eed))


### Bug Fixes

* Use `retry_async` instead of `retry` in async client ([78d90a3](https://github.com/googleapis/python-org-policy/commit/78d90a37c03a8ac0825ac3890f61e2496a86bab6))

## [1.8.3](https://github.com/googleapis/python-org-policy/compare/v1.8.2...v1.8.3) (2023-11-09)


### Documentation

* Minor formatting ([393fad7](https://github.com/googleapis/python-org-policy/commit/393fad76e8905590fdfa1349c70869f638621a89))

## [1.8.2](https://github.com/googleapis/python-org-policy/compare/v1.8.1...v1.8.2) (2023-07-04)


### Bug Fixes

* Add async context manager return types ([#218](https://github.com/googleapis/python-org-policy/issues/218)) ([2196157](https://github.com/googleapis/python-org-policy/commit/2196157c00c76089aded461ab2e07e3cbb555fd9))

## [1.8.1](https://github.com/googleapis/python-org-policy/compare/v1.8.0...v1.8.1) (2023-03-23)


### Documentation

* Fix formatting of request arg in docstring ([#211](https://github.com/googleapis/python-org-policy/issues/211)) ([042cc81](https://github.com/googleapis/python-org-policy/commit/042cc810c76332f174fd0aa05206d789afb1e74f))

## [1.8.0](https://github.com/googleapis/python-org-policy/compare/v1.7.1...v1.8.0) (2023-02-21)


### Features

* Enable "rest" transport in Python for services supporting numeric enums ([#205](https://github.com/googleapis/python-org-policy/issues/205)) ([0bd530d](https://github.com/googleapis/python-org-policy/commit/0bd530d0440c43f2cce5b886a5ab19aa5837904f))

## [1.7.1](https://github.com/googleapis/python-org-policy/compare/v1.7.0...v1.7.1) (2023-01-20)


### Bug Fixes

* Add context manager return types ([5d0504f](https://github.com/googleapis/python-org-policy/commit/5d0504fd358c27cd092796bafd1a6c0a35c481a4))


### Documentation

* Add documentation for enums ([5d0504f](https://github.com/googleapis/python-org-policy/commit/5d0504fd358c27cd092796bafd1a6c0a35c481a4))

## [1.7.0](https://github.com/googleapis/python-org-policy/compare/v1.6.0...v1.7.0) (2023-01-19)


### Features

* Support for OrgPolicy dry runs ([#197](https://github.com/googleapis/python-org-policy/issues/197)) ([a881629](https://github.com/googleapis/python-org-policy/commit/a881629f3a04c13838457a56d75ef82079eef97c))

## [1.6.0](https://github.com/googleapis/python-org-policy/compare/v1.5.0...v1.6.0) (2023-01-10)


### Features

* Add support for python 3.11 ([#195](https://github.com/googleapis/python-org-policy/issues/195)) ([197a5a9](https://github.com/googleapis/python-org-policy/commit/197a5a9c95dd84bc3a24a7ccdf729bff79b894b9))

## [1.5.0](https://github.com/googleapis/python-org-policy/compare/v1.4.1...v1.5.0) (2022-12-14)


### Features

* Add support for `google.cloud.orgpolicy.__version__` ([2d8fd20](https://github.com/googleapis/python-org-policy/commit/2d8fd208355f35f3f71f287a055c0c15d7806326))
* Add typing to proto.Message based class attributes ([2d8fd20](https://github.com/googleapis/python-org-policy/commit/2d8fd208355f35f3f71f287a055c0c15d7806326))


### Bug Fixes

* Add dict typing for client_options ([2d8fd20](https://github.com/googleapis/python-org-policy/commit/2d8fd208355f35f3f71f287a055c0c15d7806326))
* **deps:** Allow protobuf 3.19.5 ([#188](https://github.com/googleapis/python-org-policy/issues/188)) ([0d596b6](https://github.com/googleapis/python-org-policy/commit/0d596b6ff7317d77436512a0f7ebc6b862339ed5))
* **deps:** Require google-api-core &gt;=1.34.0, >=2.11.0  ([2d8fd20](https://github.com/googleapis/python-org-policy/commit/2d8fd208355f35f3f71f287a055c0c15d7806326))
* Drop usage of pkg_resources ([2d8fd20](https://github.com/googleapis/python-org-policy/commit/2d8fd208355f35f3f71f287a055c0c15d7806326))
* Fix timeout default values ([2d8fd20](https://github.com/googleapis/python-org-policy/commit/2d8fd208355f35f3f71f287a055c0c15d7806326))


### Documentation

* **samples:** Snippetgen handling of repeated enum field ([2d8fd20](https://github.com/googleapis/python-org-policy/commit/2d8fd208355f35f3f71f287a055c0c15d7806326))
* **samples:** Snippetgen should call await on the operation coroutine before calling result ([2d8fd20](https://github.com/googleapis/python-org-policy/commit/2d8fd208355f35f3f71f287a055c0c15d7806326))

## [1.4.1](https://github.com/googleapis/python-org-policy/compare/v1.4.0...v1.4.1) (2022-08-12)


### Bug Fixes

* **deps:** allow protobuf < 5.0.0 ([1a1e2e4](https://github.com/googleapis/python-org-policy/commit/1a1e2e40a4853c8b3e27533ffca0bacdbd52e1a0))
* **deps:** require proto-plus >= 1.22.0 ([1a1e2e4](https://github.com/googleapis/python-org-policy/commit/1a1e2e40a4853c8b3e27533ffca0bacdbd52e1a0))

## [1.4.0](https://github.com/googleapis/python-org-policy/compare/v1.3.3...v1.4.0) (2022-07-13)


### Features

* add audience parameter ([7f7d384](https://github.com/googleapis/python-org-policy/commit/7f7d384c1757403c4646133e47daeb6f3d433f14))


### Bug Fixes

* **deps:** require google-api-core>=1.32.0,>=2.8.0 ([#167](https://github.com/googleapis/python-org-policy/issues/167)) ([62f870a](https://github.com/googleapis/python-org-policy/commit/62f870a794649142d076ec5480b6172a782933f3))
* require python 3.7+ ([#165](https://github.com/googleapis/python-org-policy/issues/165)) ([ebafb70](https://github.com/googleapis/python-org-policy/commit/ebafb705032a43e2b3e4b96e7a93288bd4a217d0))

## [1.3.3](https://github.com/googleapis/python-org-policy/compare/v1.3.2...v1.3.3) (2022-06-03)


### Bug Fixes

* **deps:** require protobuf <4.0.0dev ([#155](https://github.com/googleapis/python-org-policy/issues/155)) ([50c659f](https://github.com/googleapis/python-org-policy/commit/50c659fd79f2f663a5988239846773019aea08e0))


### Documentation

* fix changelog header to consistent size ([#156](https://github.com/googleapis/python-org-policy/issues/156)) ([9231917](https://github.com/googleapis/python-org-policy/commit/9231917a644d0a1fe047db255269c7886eeb50c6))

## [1.3.2](https://github.com/googleapis/python-org-policy/compare/v1.3.1...v1.3.2) (2022-05-26)


### Bug Fixes

* regenerate pb2 files using grpcio-tools ([#152](https://github.com/googleapis/python-org-policy/issues/152)) ([e88e34c](https://github.com/googleapis/python-org-policy/commit/e88e34cbd3edfd918d71aed25290ae0df4e471db))

## [1.3.1](https://github.com/googleapis/python-org-policy/compare/v1.3.0...v1.3.1) (2022-03-05)


### Bug Fixes

* **deps:** require google-api-core>=1.31.5, >=2.3.2 ([#126](https://github.com/googleapis/python-org-policy/issues/126)) ([ad3f4f4](https://github.com/googleapis/python-org-policy/commit/ad3f4f49d15f290db7ac19258960a5731a73544e))
* **deps:** require proto-plus>=1.15.0 ([ad3f4f4](https://github.com/googleapis/python-org-policy/commit/ad3f4f49d15f290db7ac19258960a5731a73544e))

## [1.3.0](https://github.com/googleapis/python-org-policy/compare/v1.2.1...v1.3.0) (2022-02-18)


### Features

* add api key support ([#113](https://github.com/googleapis/python-org-policy/issues/113)) ([90fa145](https://github.com/googleapis/python-org-policy/commit/90fa1459bfce8d8980fd8fd1767b8e83026e48a9))
* Deprecates AlternativePolicySpec ([#119](https://github.com/googleapis/python-org-policy/issues/119)) ([10dde6e](https://github.com/googleapis/python-org-policy/commit/10dde6e51311a72f29c5efe0e375d751543c0211))


### Bug Fixes

* remove tests directory from wheel ([#121](https://github.com/googleapis/python-org-policy/issues/121)) ([90439ab](https://github.com/googleapis/python-org-policy/commit/90439ab7d48c8e6cd679bee3b5fb071bb69776f4))
* resolve DuplicateCredentialArgs error when using credentials_file ([0dd6187](https://github.com/googleapis/python-org-policy/commit/0dd618763d322b9bec56fd27e62a0dfad4fc5e06))


### Documentation

* add generated snippets  ([#118](https://github.com/googleapis/python-org-policy/issues/118)) ([dae6c2c](https://github.com/googleapis/python-org-policy/commit/dae6c2cc9b3b32ddf751aabd4b0d690003f24bef))

## [1.2.1](https://www.github.com/googleapis/python-org-policy/compare/v1.2.0...v1.2.1) (2021-11-01)


### Bug Fixes

* **deps:** drop packaging dependency ([1d6e752](https://www.github.com/googleapis/python-org-policy/commit/1d6e7524d8bfefd52998e887665ab3ba1b507134))
* **deps:** require google-api-core >= 1.28.0 ([1d6e752](https://www.github.com/googleapis/python-org-policy/commit/1d6e7524d8bfefd52998e887665ab3ba1b507134))


### Documentation

* list oneofs in docstring ([1d6e752](https://www.github.com/googleapis/python-org-policy/commit/1d6e7524d8bfefd52998e887665ab3ba1b507134))

## [1.2.0](https://www.github.com/googleapis/python-org-policy/compare/v1.1.0...v1.2.0) (2021-10-14)


### Features

* add support for python 3.10 ([#96](https://www.github.com/googleapis/python-org-policy/issues/96)) ([f5e795a](https://www.github.com/googleapis/python-org-policy/commit/f5e795ac66f5ecb8113f49e82baba1ffde66156f))

## [1.1.0](https://www.github.com/googleapis/python-org-policy/compare/v1.0.2...v1.1.0) (2021-10-08)


### Features

* add context manager support in client ([#92](https://www.github.com/googleapis/python-org-policy/issues/92)) ([c12c571](https://www.github.com/googleapis/python-org-policy/commit/c12c571606cb7f6467479d7f3ddf7fd4f44dbbee))


### Bug Fixes

* improper types in pagers generation ([3254812](https://www.github.com/googleapis/python-org-policy/commit/3254812ce2adeb32fe44536c3859c44756bd0c89))

## [1.0.2](https://www.github.com/googleapis/python-org-policy/compare/v1.0.1...v1.0.2) (2021-09-24)


### Bug Fixes

* add 'dict' annotation type to 'request' ([c2ea337](https://www.github.com/googleapis/python-org-policy/commit/c2ea337f06189254eeaec9e60fbf273b38e9f2d8))

## [1.0.1](https://www.github.com/googleapis/python-org-policy/compare/v1.0.0...v1.0.1) (2021-07-26)


### Bug Fixes

* **deps:** pin 'google-{api,cloud}-core', 'google-auth' to allow 2.x versions ([#65](https://www.github.com/googleapis/python-org-policy/issues/65)) ([f486869](https://www.github.com/googleapis/python-org-policy/commit/f486869b2c232f2c4934dab8e25637a45f577f9b))
* enable self signed jwt for grpc ([#71](https://www.github.com/googleapis/python-org-policy/issues/71)) ([26c70cd](https://www.github.com/googleapis/python-org-policy/commit/26c70cdc94326d5c312a6f601f2976e67087717b))


### Documentation

* add Samples section to CONTRIBUTING.rst ([#66](https://www.github.com/googleapis/python-org-policy/issues/66)) ([9cf6fc8](https://www.github.com/googleapis/python-org-policy/commit/9cf6fc8dbcfe6798a06f0704165dc58af2a5170a))


### Miscellaneous Chores

* release 1.0.1 ([#70](https://www.github.com/googleapis/python-org-policy/issues/70)) ([f0a76b6](https://www.github.com/googleapis/python-org-policy/commit/f0a76b66e5fe5535c01663f01b453c527b960b5f))

## [1.0.0](https://www.github.com/googleapis/python-org-policy/compare/v0.3.0...v1.0.0) (2021-07-01)


### Features

* add always_use_jwt_access ([#59](https://www.github.com/googleapis/python-org-policy/issues/59)) ([6acf334](https://www.github.com/googleapis/python-org-policy/commit/6acf334ca0c306603b49ab64694647985b04e83b))
* bump release level to production/stable ([#50](https://www.github.com/googleapis/python-org-policy/issues/50)) ([2b1da9e](https://www.github.com/googleapis/python-org-policy/commit/2b1da9e03aa82330b0461c78abee2fa75390d238))


### Bug Fixes

* disable always_use_jwt_access ([#62](https://www.github.com/googleapis/python-org-policy/issues/62)) ([b6bf93c](https://www.github.com/googleapis/python-org-policy/commit/b6bf93c535dee1822d3b111a8e96ca6d4d30ba55))


### Documentation

* omit mention of Python 2.7 in 'CONTRIBUTING.rst' ([#1127](https://www.github.com/googleapis/python-org-policy/issues/1127)) ([#56](https://www.github.com/googleapis/python-org-policy/issues/56)) ([540f601](https://www.github.com/googleapis/python-org-policy/commit/540f6018e9631664c0fda97ca1d0db90ab5783fd)), closes [#1126](https://www.github.com/googleapis/python-org-policy/issues/1126)

## [0.3.0](https://www.github.com/googleapis/python-org-policy/compare/v0.2.0...v0.3.0) (2021-05-16)


### Features

* add `from_service_account_info` ([#24](https://www.github.com/googleapis/python-org-policy/issues/24)) ([cb5881d](https://www.github.com/googleapis/python-org-policy/commit/cb5881dac8121617fda5a4d9df9f70c80dcc8735))
* support self-signed JWT flow for service accounts ([aade679](https://www.github.com/googleapis/python-org-policy/commit/aade679d6c04808408110292a3de805fa3364286))


### Bug Fixes

* add async client to %name_%version/init.py chore: add autogenerated snippets ([aade679](https://www.github.com/googleapis/python-org-policy/commit/aade679d6c04808408110292a3de805fa3364286))
* **deps:** add packaging requirement ([#48](https://www.github.com/googleapis/python-org-policy/issues/48)) ([3056b54](https://www.github.com/googleapis/python-org-policy/commit/3056b54822f11f0b3e2caa220a115f223bac438b))
* Fixed broken url for package. ([#38](https://www.github.com/googleapis/python-org-policy/issues/38)) ([7b27dac](https://www.github.com/googleapis/python-org-policy/commit/7b27dac39dbdda9789533502356cee6f5d9303c2)), closes [#37](https://www.github.com/googleapis/python-org-policy/issues/37)
* use correct retry deadline ([#28](https://www.github.com/googleapis/python-org-policy/issues/28)) ([5d1f86c](https://www.github.com/googleapis/python-org-policy/commit/5d1f86c3121c778f71205364af43e1f26f4c12c9))

## [0.2.0](https://www.github.com/googleapis/python-org-policy/compare/v0.1.2...v0.2.0) (2021-03-01)


### Features

* add v2 ([#21](https://www.github.com/googleapis/python-org-policy/issues/21)) ([8aaa847](https://www.github.com/googleapis/python-org-policy/commit/8aaa8472df478be10b43b34b4346084131c6e465))

## [0.1.2](https://www.github.com/googleapis/python-org-policy/compare/v0.1.1...v0.1.2) (2020-05-08)


### Bug Fixes

* add missing __init__.py ([b786474](https://www.github.com/googleapis/python-org-policy/commit/b78647490341488d3264346ef19d8c7a28f48a06))

## [0.1.1](https://www.github.com/googleapis/python-org-policy/compare/v0.1.0...v0.1.1) (2020-05-08)


### Bug Fixes

* fix setup.py ([d18203a](https://www.github.com/googleapis/python-org-policy/commit/d18203af0f7b2728ccd0695ef32cc0508fafce4c))

## 0.1.0 (2020-05-07)


### Features

* generate v1 ([51dfc91](https://www.github.com/googleapis/python-org-policy/commit/51dfc91166552ab866ee364cdf8bb6f7d0ebe41a))

# Changelog

[PyPI History][1]

[1]: https://pypi.org/project/google-cloud-workflows/#history

## [1.24.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.24.0...google-cloud-workflows-v1.24.1) (2026-12-26)


### Documentation

* drop redundant Supported Python Versions section from generated READMEs ([#19658](https://github.com/googleapis/google-cloud-python/issues/19658)) ([f097684](https://github.com/googleapis/google-cloud-python/commit/f09768472b8e17ba917c4f1d8f6e1ea7da36e07d))

## [1.24.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.23.0...google-cloud-workflows-v1.24.0) (2026-10-01)


### Features

* declare Python3.15 support ([8775794](https://github.com/googleapis/google-cloud-python/commit/8775794508e17150023c8e7152543410014458bf))

## [1.23.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.22.0...google-cloud-workflows-v1.23.0) (2026-06-22)


### Features

* regenerate google-cloud-[t-w] packages ([#17076](https://github.com/googleapis/google-cloud-python/issues/17076)) ([928a03c](https://github.com/googleapis/google-cloud-python/commit/928a03ce41fbcb82398636e89f840c00c7749cf8))

## [1.22.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.21.0...google-cloud-workflows-v1.22.0) (2026-05-06)

## [1.21.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.20.0...google-cloud-workflows-v1.21.0) (2026-03-26)


### Features

* Allow Protobuf 7.x ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* update image to us-central1-docker.pkg.dev/cloud-sdk-librarian-prod/images-prod/python-librarian-generator@sha256:f5426423676c75008c2135037e7b98f78cbb99f78b3c46fe043b6897be92d836 ([3654fe76d755dd8db62ece81d5770ec58b3624df](https://github.com/googleapis/google-cloud-python/commit/3654fe76d755dd8db62ece81d5770ec58b3624df))


### Bug Fixes

* Require Python 3.9 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Require google-api-core >= 2.11.0 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Improve type checking ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))

## [1.20.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.19.0...google-cloud-workflows-v1.20.0) (2026-01-09)


### Features

* auto-enable mTLS when supported certificates are detected ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))
* check Python and dependency versions in generated GAPICs ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))

## [1.19.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.18.2...google-cloud-workflows-v1.19.0) (2025-10-20)


### Features

* Add support for Python 3.14  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))


### Bug Fixes

* Deprecate credentials_file argument  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))

## [1.18.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.18.1...google-cloud-workflows-v1.18.2) (2025-06-11)


### Documentation

* Update import statement example in README ([8066d24](https://github.com/googleapis/google-cloud-python/commit/8066d24068e6d036dcf77e7abb5401a5ba3f8a63))

## [1.18.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.18.0...google-cloud-workflows-v1.18.1) (2025-04-12)


### Documentation

* A comment for field `revision_id` in message `.google.cloud.workflows.v1beta.Workflow` is changed ([0868067](https://github.com/googleapis/google-cloud-python/commit/086806789b47b6ff53fa17333347eb16514dc6e1))
* A comment for field `service_account` in message `.google.cloud.workflows.v1beta.Workflow` is changed ([0868067](https://github.com/googleapis/google-cloud-python/commit/086806789b47b6ff53fa17333347eb16514dc6e1))
* A comment for field `source_contents` in message `.google.cloud.workflows.v1beta.Workflow` is changed ([0868067](https://github.com/googleapis/google-cloud-python/commit/086806789b47b6ff53fa17333347eb16514dc6e1))

## [1.18.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.17.1...google-cloud-workflows-v1.18.0) (2025-03-19)


### Features

* add crypto key config to Workflow ([036658f](https://github.com/googleapis/google-cloud-python/commit/036658f6562449b5f11c0e8168e3cea07ce359c8))
* add ExecutionHistoryLevel enum ([036658f](https://github.com/googleapis/google-cloud-python/commit/036658f6562449b5f11c0e8168e3cea07ce359c8))
* add ExecutionHistoryLevel to Workflow ([036658f](https://github.com/googleapis/google-cloud-python/commit/036658f6562449b5f11c0e8168e3cea07ce359c8))
* add ListWorkflowRevisions method ([036658f](https://github.com/googleapis/google-cloud-python/commit/036658f6562449b5f11c0e8168e3cea07ce359c8))
* add tags to Workflow ([036658f](https://github.com/googleapis/google-cloud-python/commit/036658f6562449b5f11c0e8168e3cea07ce359c8))


### Documentation

* update Workflow some standard field docs ([036658f](https://github.com/googleapis/google-cloud-python/commit/036658f6562449b5f11c0e8168e3cea07ce359c8))

## [1.17.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.17.0...google-cloud-workflows-v1.17.1) (2025-03-15)


### Bug Fixes

* [Many APIs] Allow Protobuf 6.x ([4757dae](https://github.com/googleapis/google-cloud-python/commit/4757daede978618382ba46f4aa91bb9cfd9b937b))
* remove setup.cfg configuration for creating universal wheels ([#13659](https://github.com/googleapis/google-cloud-python/issues/13659)) ([59bfd42](https://github.com/googleapis/google-cloud-python/commit/59bfd42cf8a2eaeed696a7504890bce5aae815ce))

## [1.17.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.16.0...google-cloud-workflows-v1.17.0) (2025-02-12)


### Features

* Add REST Interceptors which support reading metadata ([5cdcc9d](https://github.com/googleapis/google-cloud-python/commit/5cdcc9d9d3e259c9a743895940552eb75b4554d3))
* Add support for reading selective GAPIC generation methods from service YAML ([5cdcc9d](https://github.com/googleapis/google-cloud-python/commit/5cdcc9d9d3e259c9a743895940552eb75b4554d3))

## [1.16.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.15.1...google-cloud-workflows-v1.16.0) (2024-12-12)


### Features

* Add support for opt-in debug logging ([cf4d0e0](https://github.com/googleapis/google-cloud-python/commit/cf4d0e0ddd6d9d8808bde59d8b62acb4ff7f1750))


### Bug Fixes

* Fix typing issue with gRPC metadata when key ends in -bin ([cf4d0e0](https://github.com/googleapis/google-cloud-python/commit/cf4d0e0ddd6d9d8808bde59d8b62acb4ff7f1750))

## [1.15.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.15.0...google-cloud-workflows-v1.15.1) (2024-11-11)


### Bug Fixes

* disable universe-domain validation  ([#13247](https://github.com/googleapis/google-cloud-python/issues/13247)) ([5adc8b7](https://github.com/googleapis/google-cloud-python/commit/5adc8b7d2cc8ab9707ab5a65f15270c125cee051))

## [1.15.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.14.5...google-cloud-workflows-v1.15.0) (2024-10-24)


### Features

* Add support for Python 3.13 ([#13211](https://github.com/googleapis/google-cloud-python/issues/13211)) ([f712162](https://github.com/googleapis/google-cloud-python/commit/f712162c01f065da29fffbbed1e856a1f3876b1b))

## [1.14.5](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.14.4...google-cloud-workflows-v1.14.5) (2024-07-30)


### Bug Fixes

* Retry and timeout values do not propagate in requests during pagination ([4adddf4](https://github.com/googleapis/google-cloud-python/commit/4adddf4d90634e454ee006774bfc631fc12c1700))

## [1.14.4](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.14.3...google-cloud-workflows-v1.14.4) (2024-07-08)


### Bug Fixes

* Allow Protobuf 5.x ([#12871](https://github.com/googleapis/google-cloud-python/issues/12871)) ([73b35d5](https://github.com/googleapis/google-cloud-python/commit/73b35d56f8626d99ce7c3902a8c223cc09b4ca74))

## [1.14.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.14.2...google-cloud-workflows-v1.14.3) (2024-03-05)


### Bug Fixes

* **deps:** Exclude google-auth 2.24.0 and 2.25.0 ([#12388](https://github.com/googleapis/google-cloud-python/issues/12388)) ([d2cd4ff](https://github.com/googleapis/google-cloud-python/commit/d2cd4ffd12467ad512cccd7a0e9bb897ff2ce2a7))

## [1.14.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.14.1...google-cloud-workflows-v1.14.2) (2024-02-22)


### Bug Fixes

* **deps:** [Many APIs] Require `google-api-core&gt;=1.34.1` ([#12310](https://github.com/googleapis/google-cloud-python/issues/12310)) ([41821da](https://github.com/googleapis/google-cloud-python/commit/41821da1fe08cc2aeeefc8c8f516023e4b0d0700))
* fix ValueError in test__validate_universe_domain ([f3974d4](https://github.com/googleapis/google-cloud-python/commit/f3974d46a9ba9f549e31251ebc2daeb6b9b4745a))

## [1.14.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.14.0...google-cloud-workflows-v1.14.1) (2024-02-06)


### Bug Fixes

* Add google-auth as a direct dependency ([e16032f](https://github.com/googleapis/google-cloud-python/commit/e16032ffe9b15dfd008b51f046dbb10211356998))
* Add staticmethod decorator to `_get_client_cert_source` and `_get_api_endpoint` ([e16032f](https://github.com/googleapis/google-cloud-python/commit/e16032ffe9b15dfd008b51f046dbb10211356998))
* Resolve AttributeError 'Credentials' object has no attribute 'universe_domain' ([e16032f](https://github.com/googleapis/google-cloud-python/commit/e16032ffe9b15dfd008b51f046dbb10211356998))

## [1.14.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.13.0...google-cloud-workflows-v1.14.0) (2024-02-01)


### Features

* Allow users to explicitly configure universe domain ([#12244](https://github.com/googleapis/google-cloud-python/issues/12244)) ([8d6b772](https://github.com/googleapis/google-cloud-python/commit/8d6b7729d93c1347529a3d34ed6266af55225578))

## [1.13.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.12.1...google-cloud-workflows-v1.13.0) (2023-12-07)


### Features

* Add support for python 3.12 ([f920d22](https://github.com/googleapis/google-cloud-python/commit/f920d22f59fbd31822252b9677416a6cd436eba2))
* Introduce compatibility with native namespace packages ([f920d22](https://github.com/googleapis/google-cloud-python/commit/f920d22f59fbd31822252b9677416a6cd436eba2))


### Bug Fixes

* Require proto-plus &gt;= 1.22.3 ([f920d22](https://github.com/googleapis/google-cloud-python/commit/f920d22f59fbd31822252b9677416a6cd436eba2))
* Use `retry_async` instead of `retry` in async client ([f920d22](https://github.com/googleapis/google-cloud-python/commit/f920d22f59fbd31822252b9677416a6cd436eba2))

## [1.12.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.12.0...google-cloud-workflows-v1.12.1) (2023-09-19)


### Documentation

* Minor formatting ([77bf61a](https://github.com/googleapis/google-cloud-python/commit/77bf61a36539bc2e6317dca1f954189d5241e4f1))

## [1.12.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.11.0...google-cloud-workflows-v1.12.0) (2023-08-31)


### Features

* add filter and order_by fields to ListExecutionsRequest ([541d296](https://github.com/googleapis/google-cloud-python/commit/541d296a4a4e6dd41c77b4ca603daa73a143ab0e))
* add LOG_NONE to call_log_level ([541d296](https://github.com/googleapis/google-cloud-python/commit/541d296a4a4e6dd41c77b4ca603daa73a143ab0e))
* add status, labels, duration and state_error fields to Execution ([541d296](https://github.com/googleapis/google-cloud-python/commit/541d296a4a4e6dd41c77b4ca603daa73a143ab0e))
* add UNAVAILABLE and QUEUED to state enum ([541d296](https://github.com/googleapis/google-cloud-python/commit/541d296a4a4e6dd41c77b4ca603daa73a143ab0e))

## [1.11.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-workflows-v1.10.2...google-cloud-workflows-v1.11.0) (2023-08-16)


### Features

* add call_log_level field to Workflow ([9372c15](https://github.com/googleapis/google-cloud-python/commit/9372c15f6cad7b8fe4285b638966ce53224d6c82))
* add revision_id to GetWorkflowRequest ([9372c15](https://github.com/googleapis/google-cloud-python/commit/9372c15f6cad7b8fe4285b638966ce53224d6c82))
* add state_error field to Workflow ([9372c15](https://github.com/googleapis/google-cloud-python/commit/9372c15f6cad7b8fe4285b638966ce53224d6c82))
* add UNAVAILABLE to state enum of workflow deployment ([9372c15](https://github.com/googleapis/google-cloud-python/commit/9372c15f6cad7b8fe4285b638966ce53224d6c82))
* add user_env_vars field to Workflow ([9372c15](https://github.com/googleapis/google-cloud-python/commit/9372c15f6cad7b8fe4285b638966ce53224d6c82))

## [1.10.2](https://github.com/googleapis/python-workflows/compare/v1.10.1...v1.10.2) (2023-07-04)


### Bug Fixes

* Add async context manager return types ([#255](https://github.com/googleapis/python-workflows/issues/255)) ([6c2f727](https://github.com/googleapis/python-workflows/commit/6c2f727572d6f7c1615fb153b512fe295341059f))

## [1.10.1](https://github.com/googleapis/python-workflows/compare/v1.10.0...v1.10.1) (2023-03-23)


### Documentation

* Fix formatting of request arg in docstring ([#248](https://github.com/googleapis/python-workflows/issues/248)) ([20f6578](https://github.com/googleapis/python-workflows/commit/20f6578d109fef6372ca61f8fd4f13a0d5b3325f))

## [1.10.0](https://github.com/googleapis/python-workflows/compare/v1.9.1...v1.10.0) (2023-02-17)


### Features

* Enable "rest" transport in Python for services supporting numeric enums ([#241](https://github.com/googleapis/python-workflows/issues/241)) ([3fc33a3](https://github.com/googleapis/python-workflows/commit/3fc33a33d2142a6c0e89cbf79959ca2984cf474d))

## [1.9.1](https://github.com/googleapis/python-workflows/compare/v1.9.0...v1.9.1) (2023-01-23)


### Bug Fixes

* Add context manager return types ([4424b89](https://github.com/googleapis/python-workflows/commit/4424b89c0af06db8f367a2eafae76939efd729e9))


### Documentation

* Add documentation for enums ([4424b89](https://github.com/googleapis/python-workflows/commit/4424b89c0af06db8f367a2eafae76939efd729e9))

## [1.9.0](https://github.com/googleapis/python-workflows/compare/v1.8.0...v1.9.0) (2023-01-10)


### Features

* Add support for python 3.11 ([#233](https://github.com/googleapis/python-workflows/issues/233)) ([6b7931b](https://github.com/googleapis/python-workflows/commit/6b7931bf7b69ae824aae363e701b6a6e7db23e0d))

## [1.8.0](https://github.com/googleapis/python-workflows/compare/v1.7.4...v1.8.0) (2022-12-08)


### Features

* add support for `google.cloud.workflows.__version__` ([f234644](https://github.com/googleapis/python-workflows/commit/f23464470009cbdd0c4893263dbfdeba26c80419))
* Add typing to proto.Message based class attributes ([f234644](https://github.com/googleapis/python-workflows/commit/f23464470009cbdd0c4893263dbfdeba26c80419))


### Bug Fixes

* Add dict typing for client_options ([f234644](https://github.com/googleapis/python-workflows/commit/f23464470009cbdd0c4893263dbfdeba26c80419))
* **deps:** Require google-api-core &gt;=1.34.0, >=2.11.0  ([566af4a](https://github.com/googleapis/python-workflows/commit/566af4a9d2a4c74f7a43e02b08f30bd8a7eae24f))
* Drop usage of pkg_resources ([566af4a](https://github.com/googleapis/python-workflows/commit/566af4a9d2a4c74f7a43e02b08f30bd8a7eae24f))
* Fix timeout default values ([566af4a](https://github.com/googleapis/python-workflows/commit/566af4a9d2a4c74f7a43e02b08f30bd8a7eae24f))


### Documentation

* **samples:** Snippetgen handling of repeated enum field ([f234644](https://github.com/googleapis/python-workflows/commit/f23464470009cbdd0c4893263dbfdeba26c80419))
* **samples:** Snippetgen should call await on the operation coroutine before calling result ([566af4a](https://github.com/googleapis/python-workflows/commit/566af4a9d2a4c74f7a43e02b08f30bd8a7eae24f))

## [1.7.4](https://github.com/googleapis/python-workflows/compare/v1.7.3...v1.7.4) (2022-10-07)


### Bug Fixes

* **deps:** Allow protobuf 3.19.5 ([#223](https://github.com/googleapis/python-workflows/issues/223)) ([cb3f23b](https://github.com/googleapis/python-workflows/commit/cb3f23bdc740324ed8031451214332209805ed45))

## [1.7.3](https://github.com/googleapis/python-workflows/compare/v1.7.2...v1.7.3) (2022-09-29)


### Bug Fixes

* **deps:** Require protobuf >= 3.20.2 ([#221](https://github.com/googleapis/python-workflows/issues/221)) ([f2f0c01](https://github.com/googleapis/python-workflows/commit/f2f0c01c55bb525ba9edd65b8a37965e1bcd5200))

## [1.7.2](https://github.com/googleapis/python-workflows/compare/v1.7.1...v1.7.2) (2022-08-11)


### Bug Fixes

* **deps:** allow protobuf < 5.0.0 ([#206](https://github.com/googleapis/python-workflows/issues/206)) ([012a6e1](https://github.com/googleapis/python-workflows/commit/012a6e119bea0d99f4a7a58a6a41ffa9d0015938))
* **deps:** require proto-plus >= 1.22.0 ([012a6e1](https://github.com/googleapis/python-workflows/commit/012a6e119bea0d99f4a7a58a6a41ffa9d0015938))

## [1.7.1](https://github.com/googleapis/python-workflows/compare/v1.7.0...v1.7.1) (2022-07-13)


### Bug Fixes

* **deps:** require google-api-core>=1.32.0,>=2.8.0 ([#198](https://github.com/googleapis/python-workflows/issues/198)) ([cbd80e8](https://github.com/googleapis/python-workflows/commit/cbd80e85d218f70c0fce4e7d613cef664a30ebe3))

## [1.7.0](https://github.com/googleapis/python-workflows/compare/v1.6.3...v1.7.0) (2022-07-06)


### Features

* add audience parameter ([c4a8a8d](https://github.com/googleapis/python-workflows/commit/c4a8a8d5109b91a2a0af176044ab79b20f2bcf60))


### Bug Fixes

* **deps:** require google-api-core >= 2.8.0 ([c4a8a8d](https://github.com/googleapis/python-workflows/commit/c4a8a8d5109b91a2a0af176044ab79b20f2bcf60))
* require python >= 3.7 ([#195](https://github.com/googleapis/python-workflows/issues/195)) ([6315169](https://github.com/googleapis/python-workflows/commit/6315169c0696cc8807c13c89c992d60ad8970f2e))

## [1.6.3](https://github.com/googleapis/python-workflows/compare/v1.6.2...v1.6.3) (2022-06-03)


### Bug Fixes

* **deps:** require protobuf>=3.19.0, <4.0.0dev ([#183](https://github.com/googleapis/python-workflows/issues/183)) ([d58f508](https://github.com/googleapis/python-workflows/commit/d58f508d0efc171ccb0dc6354360e6ac8f234c87))


### Documentation

* fix changelog header to consistent size ([#184](https://github.com/googleapis/python-workflows/issues/184)) ([0578027](https://github.com/googleapis/python-workflows/commit/0578027fc1d034f2706987324eb9cd9988b3b8b1))

## [1.6.2](https://github.com/googleapis/python-workflows/compare/v1.6.1...v1.6.2) (2022-05-05)


### Documentation

* fix type in docstring for map fields ([f3ec9da](https://github.com/googleapis/python-workflows/commit/f3ec9dadea8a3574a5413c635288242014b1a5ae))

## [1.6.1](https://github.com/googleapis/python-workflows/compare/v1.6.0...v1.6.1) (2022-03-05)


### Bug Fixes

* **deps:** require google-api-core>=1.31.5, >2.3.0 ([#142](https://github.com/googleapis/python-workflows/issues/142)) ([0a0280a](https://github.com/googleapis/python-workflows/commit/0a0280aa9fa93faadb1e69a0808c680f40972d24))
* **deps:** require proto-plus>=1.15.0 ([0a0280a](https://github.com/googleapis/python-workflows/commit/0a0280aa9fa93faadb1e69a0808c680f40972d24))

## [1.6.0](https://github.com/googleapis/python-workflows/compare/v1.5.0...v1.6.0) (2022-02-15)


### Features

* add api key support ([#127](https://github.com/googleapis/python-workflows/issues/127)) ([9db415f](https://github.com/googleapis/python-workflows/commit/9db415fdcc3ac7372e07b060a06751d0c8804ba8))


### Bug Fixes

* **deps:** remove unused dependency libcst ([#133](https://github.com/googleapis/python-workflows/issues/133)) ([bfadb79](https://github.com/googleapis/python-workflows/commit/bfadb7946d7960996a7d371c5b60b47057009eb5))
* resolve DuplicateCredentialArgs error when using credentials_file ([57614ee](https://github.com/googleapis/python-workflows/commit/57614eeac59b09bcbbb8bdf50369934c73802ae3))

## [1.5.0](https://www.github.com/googleapis/python-workflows/compare/v1.4.1...v1.5.0) (2021-11-05)


### Features

* add a stack_trace field to the Error messages specifying where the error occurred ([#113](https://www.github.com/googleapis/python-workflows/issues/113)) ([22f55d3](https://www.github.com/googleapis/python-workflows/commit/22f55d30c57d31bf8d0839bd7289e1392ff65a18))
* add call_log_level field to Execution messages ([22f55d3](https://www.github.com/googleapis/python-workflows/commit/22f55d30c57d31bf8d0839bd7289e1392ff65a18))

## [1.4.1](https://www.github.com/googleapis/python-workflows/compare/v1.4.0...v1.4.1) (2021-11-01)


### Bug Fixes

* **deps:** drop packaging dependency ([a294177](https://www.github.com/googleapis/python-workflows/commit/a294177e4d23f35e60fdcaa2023efea9bce366a4))
* **deps:** require google-api-core >= 1.28.0 ([a294177](https://www.github.com/googleapis/python-workflows/commit/a294177e4d23f35e60fdcaa2023efea9bce366a4))


### Documentation

* list oneofs in docstring ([a294177](https://www.github.com/googleapis/python-workflows/commit/a294177e4d23f35e60fdcaa2023efea9bce366a4))

## [1.4.0](https://www.github.com/googleapis/python-workflows/compare/v1.3.0...v1.4.0) (2021-10-19)


### Features

* add support for python 3.10 ([#106](https://www.github.com/googleapis/python-workflows/issues/106)) ([7eac117](https://www.github.com/googleapis/python-workflows/commit/7eac117640b08704291d561370630aad388efb0c))

## [1.3.0](https://www.github.com/googleapis/python-workflows/compare/v1.2.3...v1.3.0) (2021-10-08)


### Features

* add context manager support in client ([#102](https://www.github.com/googleapis/python-workflows/issues/102)) ([090c723](https://www.github.com/googleapis/python-workflows/commit/090c723e249c62fa29a519fd1aebdf205d12b03e))

## [1.2.3](https://www.github.com/googleapis/python-workflows/compare/v1.2.2...v1.2.3) (2021-09-30)


### Bug Fixes

* improper types in pagers generation ([f33a1b9](https://www.github.com/googleapis/python-workflows/commit/f33a1b902c6d66222b2bd217f81f42188de24e65))

## [1.2.2](https://www.github.com/googleapis/python-workflows/compare/v1.2.1...v1.2.2) (2021-09-24)


### Bug Fixes

* add 'dict' annotation type to 'request' ([8e778a3](https://www.github.com/googleapis/python-workflows/commit/8e778a39b1a655867d129df4dbd573ac4763cd19))

## [1.2.1](https://www.github.com/googleapis/python-workflows/compare/v1.2.0...v1.2.1) (2021-07-26)


### Bug Fixes

* **deps:** pin 'google-{api,cloud}-core', 'google-auth' to allow 2.x versions ([#75](https://www.github.com/googleapis/python-workflows/issues/75)) ([cd2684f](https://www.github.com/googleapis/python-workflows/commit/cd2684fd73e7bf68ce413370aec5819a9c5e35a1))
* enable self signed jwt for grpc ([#81](https://www.github.com/googleapis/python-workflows/issues/81)) ([5abf2bc](https://www.github.com/googleapis/python-workflows/commit/5abf2bca6fff87008386e1505aba86765c318fec))


### Documentation

* add Samples section to CONTRIBUTING.rst ([#76](https://www.github.com/googleapis/python-workflows/issues/76)) ([8eb851b](https://www.github.com/googleapis/python-workflows/commit/8eb851b40624f56fc805fec00b0731c60ec3b568))


### Miscellaneous Chores

* release as 1.2.1 ([#80](https://www.github.com/googleapis/python-workflows/issues/80)) ([b3ece19](https://www.github.com/googleapis/python-workflows/commit/b3ece19a7b671846ef49ade9a54d1b01f8ff2b69))

## [1.2.0](https://www.github.com/googleapis/python-workflows/compare/v1.1.0...v1.2.0) (2021-07-01)


### Features

* add always_use_jwt_access ([#68](https://www.github.com/googleapis/python-workflows/issues/68)) ([a88f246](https://www.github.com/googleapis/python-workflows/commit/a88f2466a906fdec0ebf4d772967cdf334b8ac91))


### Bug Fixes

* disable always_use_jwt_access ([#72](https://www.github.com/googleapis/python-workflows/issues/72)) ([2085463](https://www.github.com/googleapis/python-workflows/commit/20854636d22eefd738872ef4fa8b280a2f6989ec))
* exclude docs and tests from package ([#63](https://www.github.com/googleapis/python-workflows/issues/63)) ([ff68d16](https://www.github.com/googleapis/python-workflows/commit/ff68d16bb68960dbee188771f6f334ab69a98b23))


### Documentation

* omit mention of Python 2.7 in 'CONTRIBUTING.rst' ([#1127](https://www.github.com/googleapis/python-workflows/issues/1127)) ([#65](https://www.github.com/googleapis/python-workflows/issues/65)) ([10341d6](https://www.github.com/googleapis/python-workflows/commit/10341d6b7adf284507d5f99dc68bae34e4360be9))

## [1.1.0](https://www.github.com/googleapis/python-workflows/compare/v1.0.0...v1.1.0) (2021-06-16)


### Features

* support self-signed JWT flow for service accounts ([1165c47](https://www.github.com/googleapis/python-workflows/commit/1165c47754c62c4538e254c59909aaa50190dbde))


### Bug Fixes

* add async client to %name_%version/init.py ([1165c47](https://www.github.com/googleapis/python-workflows/commit/1165c47754c62c4538e254c59909aaa50190dbde))

## [1.0.0](https://www.github.com/googleapis/python-workflows/compare/v0.3.0...v1.0.0) (2021-06-02)


### Features

* bump release level to production/stable ([#54](https://www.github.com/googleapis/python-workflows/issues/54)) ([3cd61a5](https://www.github.com/googleapis/python-workflows/commit/3cd61a5670707e56a67749a31805e091e0ab87b2))

## [0.3.0](https://www.github.com/googleapis/python-workflows/compare/v0.2.0...v0.3.0) (2021-04-30)


### Features

* add v1 ([#36](https://www.github.com/googleapis/python-workflows/issues/36)) ([a843aae](https://www.github.com/googleapis/python-workflows/commit/a843aaed7e295f951650b81ce3da5cbece4ebab7))

## [0.2.0](https://www.github.com/googleapis/python-workflows/compare/v0.1.0...v0.2.0) (2021-01-21)


### Features

* add 'from_service_account_info' factory to clients ([887df00](https://www.github.com/googleapis/python-workflows/commit/887df0046f4350cb515036fba4df608d8adec687))
* add common resource path helpers; expose client transport; remove gRPC send/recv limit ([#12](https://www.github.com/googleapis/python-workflows/issues/12)) ([672d821](https://www.github.com/googleapis/python-workflows/commit/672d8218d27238bfbe7443355accebde6e9ae6da))


### Bug Fixes

* fix sphinx identifiers ([887df00](https://www.github.com/googleapis/python-workflows/commit/887df0046f4350cb515036fba4df608d8adec687))


### Documentation

* fix type annotations ([#4](https://www.github.com/googleapis/python-workflows/issues/4)) ([60d3930](https://www.github.com/googleapis/python-workflows/commit/60d393078c39eec8756c65338860e46aa641d31d))
* remove note on editable installs ([#5](https://www.github.com/googleapis/python-workflows/issues/5)) ([4dddd59](https://www.github.com/googleapis/python-workflows/commit/4dddd59e87b788c3feb6a8cc3441a0105f5d5aad))

## 0.1.0 (2020-09-24)


### Features

* add workflows v1beta ([8ec2882](https://www.github.com/googleapis/python-workflows/commit/8ec28824c2b3d7ff7dab1b14c22cca0ab7da0370))

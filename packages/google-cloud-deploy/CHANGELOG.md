# Changelog

[PyPI History][1]

[1]: https://pypi.org/project/google-cloud-deploy/#history

## [2.12.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.12.0...google-cloud-deploy-v2.12.1) (2026-12-26)


### Documentation

* drop redundant Supported Python Versions section from generated READMEs ([#19658](https://github.com/googleapis/google-cloud-python/issues/19658)) ([f097684](https://github.com/googleapis/google-cloud-python/commit/f09768472b8e17ba917c4f1d8f6e1ea7da36e07d))

## [2.12.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.11.0...google-cloud-deploy-v2.12.0) (2026-10-01)


### Features

* declare Python3.15 support ([8775794](https://github.com/googleapis/google-cloud-python/commit/8775794508e17150023c8e7152543410014458bf))

## [2.11.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.10.0...google-cloud-deploy-v2.11.0) (2026-06-02)


### Features

* regenerate google-cloud-d packages (#17092) ([d49a2b9412b4ee9105125db36104a3e18344e0ad](https://github.com/googleapis/google-cloud-python/commit/d49a2b9412b4ee9105125db36104a3e18344e0ad))

## [2.10.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.9.0...google-cloud-deploy-v2.10.0) (2026-03-26)


### Features

* Allow Protobuf 7.x ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* update image to us-central1-docker.pkg.dev/cloud-sdk-librarian-prod/images-prod/python-librarian-generator@sha256:f5426423676c75008c2135037e7b98f78cbb99f78b3c46fe043b6897be92d836 ([3654fe76d755dd8db62ece81d5770ec58b3624df](https://github.com/googleapis/google-cloud-python/commit/3654fe76d755dd8db62ece81d5770ec58b3624df))


### Bug Fixes

* Require Python 3.9 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Require google-api-core >= 2.11.0 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Improve type checking ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))

## [2.9.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.8.0...google-cloud-deploy-v2.9.0) (2026-01-08)


### Features

* auto-enable mTLS when supported certificates are detected ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))
* check Python and dependency versions in generated GAPICs ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))

## [2.8.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.7.1...google-cloud-deploy-v2.8.0) (2025-10-16)


### Features

* Add support for Python 3.14  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))


### Bug Fixes

* Deprecate credentials_file argument  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))

## [2.7.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.7.0...google-cloud-deploy-v2.7.1) (2025-05-08)


### Bug Fixes

* correct pattern of unused resource definition, Revision ([fe6f95f](https://github.com/googleapis/google-cloud-python/commit/fe6f95fbab89079a49bd7d48bd50d9a93ef2a963))


### Documentation

* Comments updated for fields in several different resources ([fe6f95f](https://github.com/googleapis/google-cloud-python/commit/fe6f95fbab89079a49bd7d48bd50d9a93ef2a963))

## [2.7.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.6.3...google-cloud-deploy-v2.7.0) (2025-04-12)


### Features

* Add resource definition for Revision ([831dd1d](https://github.com/googleapis/google-cloud-python/commit/831dd1d815e29c54f0ba9428e799bf805970c574))


### Documentation

* Typos fixes and small improvements ([831dd1d](https://github.com/googleapis/google-cloud-python/commit/831dd1d815e29c54f0ba9428e799bf805970c574))

## [2.6.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.6.2...google-cloud-deploy-v2.6.3) (2025-03-21)


### Documentation

* [google-cloud-deploy] fix typo in comments ([#13694](https://github.com/googleapis/google-cloud-python/issues/13694)) ([00baa06](https://github.com/googleapis/google-cloud-python/commit/00baa069072a021b874b08917466ac6178d9f41d))

## [2.6.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.6.1...google-cloud-deploy-v2.6.2) (2025-03-15)


### Bug Fixes

* [Many APIs] Allow Protobuf 6.x ([feb5353](https://github.com/googleapis/google-cloud-python/commit/feb53532240bb70a94b359b519f0f41f95875a33))
* remove setup.cfg configuration for creating universal wheels ([#13659](https://github.com/googleapis/google-cloud-python/issues/13659)) ([59bfd42](https://github.com/googleapis/google-cloud-python/commit/59bfd42cf8a2eaeed696a7504890bce5aae815ce))

## [2.6.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.6.0...google-cloud-deploy-v2.6.1) (2025-02-18)


### Bug Fixes

* **deps:** Require grpc-google-iam-v1&gt;=0.14.0 ([16e14c8](https://github.com/googleapis/google-cloud-python/commit/16e14c8d547864360dcab45d90e9e55169204fc6))

## [2.6.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.5.0...google-cloud-deploy-v2.6.0) (2025-02-12)


### Features

* Add REST Interceptors which support reading metadata ([e92d527](https://github.com/googleapis/google-cloud-python/commit/e92d52797ffbce45d033eb81af24e0cad32baa55))
* Add support for reading selective GAPIC generation methods from service YAML ([e92d527](https://github.com/googleapis/google-cloud-python/commit/e92d52797ffbce45d033eb81af24e0cad32baa55))


### Documentation

* Minor documentation improvements ([3e64234](https://github.com/googleapis/google-cloud-python/commit/3e64234e201bbbaaceb39e8b0da0258c3d5be3b2))

## [2.5.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.4.1...google-cloud-deploy-v2.5.0) (2024-12-12)


### Features

* A new field `dns_endpoint` is added to message `.google.cloud.deploy.v1.GkeCluster` ([a33d01b](https://github.com/googleapis/google-cloud-python/commit/a33d01b5f63a30bae8afaf90ad7f29f73c66a02d))
* Add support for opt-in debug logging ([19ed3be](https://github.com/googleapis/google-cloud-python/commit/19ed3bec7fcbc09aa5828180778ffc828d3eafa3))


### Bug Fixes

* Fix typing issue with gRPC metadata when key ends in -bin ([19ed3be](https://github.com/googleapis/google-cloud-python/commit/19ed3bec7fcbc09aa5828180778ffc828d3eafa3))


### Documentation

* `skaffold_version` field is no longer explicitly marked as optional ([d26c55b](https://github.com/googleapis/google-cloud-python/commit/d26c55b78f1522dd3a1628dc41d4c76063334c25))
* A comment for field `internal_ip` in message `.google.cloud.deploy.v1.GkeCluster` is changed ([a33d01b](https://github.com/googleapis/google-cloud-python/commit/a33d01b5f63a30bae8afaf90ad7f29f73c66a02d))
* A comment for field `requested_cancellation` in message `.google.cloud.deploy.v1.OperationMetadata` is changed ([a33d01b](https://github.com/googleapis/google-cloud-python/commit/a33d01b5f63a30bae8afaf90ad7f29f73c66a02d))
* A comment for field `skaffold_version` in message `.google.cloud.deploy.v1.Release` is changed ([a33d01b](https://github.com/googleapis/google-cloud-python/commit/a33d01b5f63a30bae8afaf90ad7f29f73c66a02d))
* documentation improvements ([d26c55b](https://github.com/googleapis/google-cloud-python/commit/d26c55b78f1522dd3a1628dc41d4c76063334c25))

## [2.4.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.4.0...google-cloud-deploy-v2.4.1) (2024-11-21)


### Documentation

* minor documentation updates ([d64e75a](https://github.com/googleapis/google-cloud-python/commit/d64e75a93577cf7b4acefcbc939a0627557be93e))

## [2.4.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.3.0...google-cloud-deploy-v2.4.0) (2024-11-14)


### Features

* A new field `timed_promote_release_condition` is added to message `.google.cloud.deploy.v1.AutomationRuleCondition` ([f7470ad](https://github.com/googleapis/google-cloud-python/commit/f7470ad3e053ad29b3ea9956b04c64c796a94881))
* A new field `timed_promote_release_operation` is added to message `.google.cloud.deploy.v1.AutomationRun` ([f7470ad](https://github.com/googleapis/google-cloud-python/commit/f7470ad3e053ad29b3ea9956b04c64c796a94881))
* A new field `timed_promote_release_rule` is added to message `.google.cloud.deploy.v1.AutomationRule` ([f7470ad](https://github.com/googleapis/google-cloud-python/commit/f7470ad3e053ad29b3ea9956b04c64c796a94881))
* A new message `TimedPromoteReleaseCondition` is added ([f7470ad](https://github.com/googleapis/google-cloud-python/commit/f7470ad3e053ad29b3ea9956b04c64c796a94881))
* A new message `TimedPromoteReleaseOperation` is added ([f7470ad](https://github.com/googleapis/google-cloud-python/commit/f7470ad3e053ad29b3ea9956b04c64c796a94881))
* A new message `TimedPromoteReleaseRule` is added ([f7470ad](https://github.com/googleapis/google-cloud-python/commit/f7470ad3e053ad29b3ea9956b04c64c796a94881))


### Documentation

* A comment for field `target_id` in message `.google.cloud.deploy.v1.AutomationRun` is changed ([f7470ad](https://github.com/googleapis/google-cloud-python/commit/f7470ad3e053ad29b3ea9956b04c64c796a94881))

## [2.3.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.2.0...google-cloud-deploy-v2.3.0) (2024-10-31)


### Features

* added new fields for the Automation Repair rule ([5bad720](https://github.com/googleapis/google-cloud-python/commit/5bad72013c2ad2727bdf3628454437e2047b2c9b))
* added route destination related fields to Gateway service mesh message ([5bad720](https://github.com/googleapis/google-cloud-python/commit/5bad72013c2ad2727bdf3628454437e2047b2c9b))


### Bug Fixes

* disable universe-domain validation ([53c951e](https://github.com/googleapis/google-cloud-python/commit/53c951e90ad1d702fa507495532086d5d2f6b3c0))

## [2.2.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.1.0...google-cloud-deploy-v2.2.0) (2024-10-24)


### Features

* Add support for Python 3.13 ([#13202](https://github.com/googleapis/google-cloud-python/issues/13202)) ([5b1f2f3](https://github.com/googleapis/google-cloud-python/commit/5b1f2f3a81ed171b643812e67a7ed179b9b703ea))

## [2.1.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.0.1...google-cloud-deploy-v2.1.0) (2024-10-08)


### Features

* added support for deploy policies ([bbe5daf](https://github.com/googleapis/google-cloud-python/commit/bbe5daf0c71a02ae780c7609d433787dec1bc168))


### Documentation

* Minor documentation updates ([bbe5daf](https://github.com/googleapis/google-cloud-python/commit/bbe5daf0c71a02ae780c7609d433787dec1bc168))

## [2.0.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v2.0.0...google-cloud-deploy-v2.0.1) (2024-08-08)


### Documentation

* very minor documentation updates ([477c8e4](https://github.com/googleapis/google-cloud-python/commit/477c8e4438b5ca2f05095955fd03cb5a6f189292))

## [2.0.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.19.1...google-cloud-deploy-v2.0.0) (2024-07-30)


### ⚠ BREAKING CHANGES

* Remove an API that was mistakenly made public

### Features

* [google-cloud-deploy] added support for deploy policies ([40a5c2a](https://github.com/googleapis/google-cloud-python/commit/40a5c2a1a9b8061615eedc24d0ff55e1c8bdffe9))
* [google-cloud-deploy] added support for new custom target type and deploy policy platform logs ([40a5c2a](https://github.com/googleapis/google-cloud-python/commit/40a5c2a1a9b8061615eedc24d0ff55e1c8bdffe9))
* Add support for different Pod selector labels when doing canaries ([cf7022d](https://github.com/googleapis/google-cloud-python/commit/cf7022d39d41599023db6f15aa29b625e398270a))
* added support for configuring a proxy_url to a Kubernetes server ([40a5c2a](https://github.com/googleapis/google-cloud-python/commit/40a5c2a1a9b8061615eedc24d0ff55e1c8bdffe9))


### Bug Fixes

* Remove an API that was mistakenly made public ([cf7022d](https://github.com/googleapis/google-cloud-python/commit/cf7022d39d41599023db6f15aa29b625e398270a))
* Retry and timeout values do not propagate in requests during pagination ([52db52e](https://github.com/googleapis/google-cloud-python/commit/52db52ea05c6883b07956d323fdd1d3029806374))
* Retry and timeout values do not propagate in requests during pagination ([ba1064f](https://github.com/googleapis/google-cloud-python/commit/ba1064fd6a63ccbe8a390c0026f32c5772c728a5))


### Documentation

* small corrections to Cloud Deploy API documentation ([40a5c2a](https://github.com/googleapis/google-cloud-python/commit/40a5c2a1a9b8061615eedc24d0ff55e1c8bdffe9))

## [1.19.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.19.0...google-cloud-deploy-v1.19.1) (2024-07-08)


### Bug Fixes

* Allow Protobuf 5.x ([#12866](https://github.com/googleapis/google-cloud-python/issues/12866)) ([40e1810](https://github.com/googleapis/google-cloud-python/commit/40e18101eaaeefe4baa090c3b4f7a96209ea5735))

## [1.19.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.18.1...google-cloud-deploy-v1.19.0) (2024-05-16)


### Features

* [google-cloud-deploy] add Skaffold verbose support to Execution Environment properties ([#12701](https://github.com/googleapis/google-cloud-python/issues/12701)) ([03c7b0c](https://github.com/googleapis/google-cloud-python/commit/03c7b0c78a5304d2195f200ab94e51ac386a92c4))

## [1.18.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.18.0...google-cloud-deploy-v1.18.1) (2024-05-07)


### Documentation

* small corrections to Cloud Deploy API documentation ([dbe7988](https://github.com/googleapis/google-cloud-python/commit/dbe798803e57c6eedd1ce1dfb9c16fede488f4a1))

## [1.18.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.17.3...google-cloud-deploy-v1.18.0) (2024-04-22)


### Features

* add Skaffold remote config support for GCB repos ([bd918e6](https://github.com/googleapis/google-cloud-python/commit/bd918e6e8dbb39c648e7ad6b309e3be4145515a4))


### Documentation

* clarified related comments ([bd918e6](https://github.com/googleapis/google-cloud-python/commit/bd918e6e8dbb39c648e7ad6b309e3be4145515a4))

## [1.17.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.17.2...google-cloud-deploy-v1.17.3) (2024-03-05)


### Bug Fixes

* **deps:** Exclude google-auth 2.24.0 and 2.25.0 ([#12384](https://github.com/googleapis/google-cloud-python/issues/12384)) ([c69966f](https://github.com/googleapis/google-cloud-python/commit/c69966fa7aac2cba4e22513e4a053b3754f8ea5e))

## [1.17.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.17.1...google-cloud-deploy-v1.17.2) (2024-02-22)


### Bug Fixes

* [Many APIs] fix `ValueError` in `test__validate_universe_domain` ([#12282](https://github.com/googleapis/google-cloud-python/issues/12282)) ([b985096](https://github.com/googleapis/google-cloud-python/commit/b985096d43add8214172ff993e00293e6c8757cb))
* **deps:** [Many APIs] Require `google-api-core&gt;=1.34.1` ([#12306](https://github.com/googleapis/google-cloud-python/issues/12306)) ([1e787f2](https://github.com/googleapis/google-cloud-python/commit/1e787f2079ac41ce634c7b90f02a6597cecb64be))

## [1.17.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.17.0...google-cloud-deploy-v1.17.1) (2024-02-06)


### Bug Fixes

* Add google-auth as a direct dependency ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))
* Add staticmethod decorator to _get_client_cert_source and _get_api_endpoint ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))
* Resolve AttributeError 'Credentials' object has no attribute 'universe_domain' ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))

## [1.17.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.16.0...google-cloud-deploy-v1.17.0) (2024-02-01)


### Features

* Allow users to explicitly configure universe domain ([#12239](https://github.com/googleapis/google-cloud-python/issues/12239)) ([8004d15](https://github.com/googleapis/google-cloud-python/commit/8004d15d9e6baa4dc5bc3f09d528e176d54d9ec5))

## [1.16.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.15.0...google-cloud-deploy-v1.16.0) (2024-01-12)


### Features

* Add stable cutback duration configuration to the k8s gateway service mesh deployment strategy ([e68b735](https://github.com/googleapis/google-cloud-python/commit/e68b73587d0944506f93425f9f09da1da4c220b3))
* Updated logging protos with new fields ([e68b735](https://github.com/googleapis/google-cloud-python/commit/e68b73587d0944506f93425f9f09da1da4c220b3))


### Documentation

* Fixed a number of comments ([e68b735](https://github.com/googleapis/google-cloud-python/commit/e68b73587d0944506f93425f9f09da1da4c220b3))

## [1.15.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.14.0...google-cloud-deploy-v1.15.0) (2023-12-07)


### Features

* Add custom target type support ([f4938c0](https://github.com/googleapis/google-cloud-python/commit/f4938c05ef84a93bf05b6012053baece659caa63))
* Add revision tagging for one of the Cloud Run deployment strategies ([f4938c0](https://github.com/googleapis/google-cloud-python/commit/f4938c05ef84a93bf05b6012053baece659caa63))
* Add support for python 3.12 ([b96013d](https://github.com/googleapis/google-cloud-python/commit/b96013d2c31e3602bb885bf8d7296cc49c3a4642))
* Introduce compatibility with native namespace packages ([b96013d](https://github.com/googleapis/google-cloud-python/commit/b96013d2c31e3602bb885bf8d7296cc49c3a4642))


### Bug Fixes

* Require proto-plus &gt;= 1.22.3 ([b96013d](https://github.com/googleapis/google-cloud-python/commit/b96013d2c31e3602bb885bf8d7296cc49c3a4642))
* Use `retry_async` instead of `retry` in async client ([b96013d](https://github.com/googleapis/google-cloud-python/commit/b96013d2c31e3602bb885bf8d7296cc49c3a4642))


### Documentation

* Fixed a number of comments. ([f4938c0](https://github.com/googleapis/google-cloud-python/commit/f4938c05ef84a93bf05b6012053baece659caa63))

## [1.14.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.13.0...google-cloud-deploy-v1.14.0) (2023-11-02)


### Features

* add Automation API and Rollback API  ([9748909](https://github.com/googleapis/google-cloud-python/commit/9748909247547bdb1e71d1e35ba0b23788f8f40c))


### Documentation

* small documentation updates ([9748909](https://github.com/googleapis/google-cloud-python/commit/9748909247547bdb1e71d1e35ba0b23788f8f40c))

## [1.13.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.12.1...google-cloud-deploy-v1.13.0) (2023-11-02)


### Features

* added platform log RolloutUpdateEvent ([#11853](https://github.com/googleapis/google-cloud-python/issues/11853)) ([b709075](https://github.com/googleapis/google-cloud-python/commit/b70907511e7e2dc8932d3d97ce02791281456ea5))

## [1.12.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.12.0...google-cloud-deploy-v1.12.1) (2023-09-19)


### Documentation

* Minor formatting ([#11632](https://github.com/googleapis/google-cloud-python/issues/11632)) ([dbee08f](https://github.com/googleapis/google-cloud-python/commit/dbee08f2df63e1906ba13b0d3060eec5a80c79e2))

## [1.12.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.11.1...google-cloud-deploy-v1.12.0) (2023-08-03)


### Features

* added support for predeploy and postdeploy actions ([#11529](https://github.com/googleapis/google-cloud-python/issues/11529)) ([cd98cdb](https://github.com/googleapis/google-cloud-python/commit/cd98cdb817ffc103a7d4b33be2f604ddc67e87f1))

## [1.11.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.11.0...google-cloud-deploy-v1.11.1) (2023-07-20)


### Documentation

* small documentation updates ([#11499](https://github.com/googleapis/google-cloud-python/issues/11499)) ([cca7184](https://github.com/googleapis/google-cloud-python/commit/cca7184e477388f1c9ca9a9a4661b4dadd2f4fef))

## [1.11.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.10.1...google-cloud-deploy-v1.11.0) (2023-07-11)


### Features

* added support routeUpdateWaitTime field for Deployment Strategies ([#11478](https://github.com/googleapis/google-cloud-python/issues/11478)) ([c1ebd34](https://github.com/googleapis/google-cloud-python/commit/c1ebd34e3ed674ba1058e5aa01600814edbd0727))

## [1.10.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.10.0...google-cloud-deploy-v1.10.1) (2023-07-05)


### Bug Fixes

* Add async context manager return types ([#11445](https://github.com/googleapis/google-cloud-python/issues/11445)) ([98bddda](https://github.com/googleapis/google-cloud-python/commit/98bdddafc821e2fc6e86a31965da0c46899aa229))

## [1.10.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-deploy-v1.9.0...google-cloud-deploy-v1.10.0) (2023-06-21)


### Features

* Add deploy parameters for cloud deploy ([1fcd772](https://github.com/googleapis/google-cloud-python/commit/1fcd7721b34232b07eb69e92ec13f20f103b224f))
* Add support for disabling Pod overprovisioning in the progressive deployment strategy configuration for a Kubernetes Target ([1fcd772](https://github.com/googleapis/google-cloud-python/commit/1fcd7721b34232b07eb69e92ec13f20f103b224f))

## [1.9.0](https://github.com/googleapis/python-deploy/compare/v1.8.0...v1.9.0) (2023-05-25)


### Features

* Added support for DeployArtifacts ([3c6733e](https://github.com/googleapis/python-deploy/commit/3c6733ea3523bde28ac43a0e1e443e5d5ae4dc32))
* Added support for in cluster verification ([3c6733e](https://github.com/googleapis/python-deploy/commit/3c6733ea3523bde28ac43a0e1e443e5d5ae4dc32))

## [1.8.0](https://github.com/googleapis/python-deploy/compare/v1.7.0...v1.8.0) (2023-03-24)


### Features

* Added supported for Cloud Deploy Progressive Deployment Strategy ([f8f2a5e](https://github.com/googleapis/python-deploy/commit/f8f2a5eda3069e85716fea58987485374e60fa49))


### Documentation

* Deprecate TYPE_RENDER_STATUES_CHANGE, use RELEASE_RENDER log type instead ([f8f2a5e](https://github.com/googleapis/python-deploy/commit/f8f2a5eda3069e85716fea58987485374e60fa49))
* Fix formatting of request arg in docstring ([f8f2a5e](https://github.com/googleapis/python-deploy/commit/f8f2a5eda3069e85716fea58987485374e60fa49))

## [1.7.0](https://github.com/googleapis/python-deploy/compare/v1.6.1...v1.7.0) (2023-02-16)


### Features

* Enable "rest" transport in Python for services supporting numeric enums ([#155](https://github.com/googleapis/python-deploy/issues/155)) ([3d6d5fe](https://github.com/googleapis/python-deploy/commit/3d6d5fe5c742361a9b00c4826e98d1d450743931))

## [1.6.1](https://github.com/googleapis/python-deploy/compare/v1.6.0...v1.6.1) (2023-01-20)


### Bug Fixes

* Add context manager return types ([24facad](https://github.com/googleapis/python-deploy/commit/24facade12e7fa2fc41bc58ca9570acf3877e3f3))


### Documentation

* Add documentation for enums ([24facad](https://github.com/googleapis/python-deploy/commit/24facade12e7fa2fc41bc58ca9570acf3877e3f3))

## [1.6.0](https://github.com/googleapis/python-deploy/compare/v1.5.0...v1.6.0) (2023-01-10)


### Features

* Add support for python 3.11 ([#147](https://github.com/googleapis/python-deploy/issues/147)) ([13de673](https://github.com/googleapis/python-deploy/commit/13de6730b4471d62fdeb17ab07b381d96004d194))

## [1.5.0](https://github.com/googleapis/python-deploy/compare/v1.4.1...v1.5.0) (2022-12-15)


### Features

* Add support for `google.cloud.deploy.__version__` ([7e8512a](https://github.com/googleapis/python-deploy/commit/7e8512ae846ec1e356e3a99d64b1664f3c23e268))
* Add typing to proto.Message based class attributes ([7e8512a](https://github.com/googleapis/python-deploy/commit/7e8512ae846ec1e356e3a99d64b1664f3c23e268))


### Bug Fixes

* Add dict typing for client_options ([7e8512a](https://github.com/googleapis/python-deploy/commit/7e8512ae846ec1e356e3a99d64b1664f3c23e268))
* **deps:** Require google-api-core &gt;=1.34.0, >=2.11.0  ([2e193c3](https://github.com/googleapis/python-deploy/commit/2e193c3e0369a02bd0feba4f7d0fb4a65a3df935))
* Drop usage of pkg_resources ([2e193c3](https://github.com/googleapis/python-deploy/commit/2e193c3e0369a02bd0feba4f7d0fb4a65a3df935))
* Fix timeout default values ([2e193c3](https://github.com/googleapis/python-deploy/commit/2e193c3e0369a02bd0feba4f7d0fb4a65a3df935))


### Documentation

* **samples:** Snippetgen handling of repeated enum field ([7e8512a](https://github.com/googleapis/python-deploy/commit/7e8512ae846ec1e356e3a99d64b1664f3c23e268))
* **samples:** Snippetgen should call await on the operation coroutine before calling result ([2e193c3](https://github.com/googleapis/python-deploy/commit/2e193c3e0369a02bd0feba4f7d0fb4a65a3df935))

## [1.4.1](https://github.com/googleapis/python-deploy/compare/v1.4.0...v1.4.1) (2022-10-07)


### Bug Fixes

* **deps:** Allow protobuf 3.19.5 ([#137](https://github.com/googleapis/python-deploy/issues/137)) ([045381a](https://github.com/googleapis/python-deploy/commit/045381a445a610629d06016b0637b365f1299983))

## [1.4.0](https://github.com/googleapis/python-deploy/compare/v1.3.1...v1.4.0) (2022-09-29)


### Features

* Publish new JobRun resource and associated methods for Google Cloud Deploy ([#133](https://github.com/googleapis/python-deploy/issues/133)) ([03ab410](https://github.com/googleapis/python-deploy/commit/03ab410ee01e20e3d1051fa8d8003300c871d82c))


### Bug Fixes

* **deps:** Require protobuf >= 3.20.2 ([#135](https://github.com/googleapis/python-deploy/issues/135)) ([c271ac1](https://github.com/googleapis/python-deploy/commit/c271ac1163bda6cc415c41c0a2651a7f72dd40fe))

## [1.3.1](https://github.com/googleapis/python-deploy/compare/v1.3.0...v1.3.1) (2022-08-11)


### Bug Fixes

* **deps:** allow protobuf < 5.0.0 ([#118](https://github.com/googleapis/python-deploy/issues/118)) ([8afd6d3](https://github.com/googleapis/python-deploy/commit/8afd6d3ba9171ab957547245294305dd78101767))
* **deps:** require proto-plus >= 1.22.0 ([8afd6d3](https://github.com/googleapis/python-deploy/commit/8afd6d3ba9171ab957547245294305dd78101767))

## [1.3.0](https://github.com/googleapis/python-deploy/compare/v1.2.1...v1.3.0) (2022-07-14)


### Features

* add audience parameter ([580906e](https://github.com/googleapis/python-deploy/commit/580906ef7eb335df2de5802c29fac08c3a231b80))


### Bug Fixes

* **deps:** require google-api-core>=1.32.0,>=2.8.0 ([#109](https://github.com/googleapis/python-deploy/issues/109)) ([580906e](https://github.com/googleapis/python-deploy/commit/580906ef7eb335df2de5802c29fac08c3a231b80))
* require python 3.7+ ([#111](https://github.com/googleapis/python-deploy/issues/111)) ([5d60fe9](https://github.com/googleapis/python-deploy/commit/5d60fe95eda61d86cd08b1173ee2551594d6f94d))

## [1.2.1](https://github.com/googleapis/python-deploy/compare/v1.2.0...v1.2.1) (2022-06-03)


### Bug Fixes

* **deps:** require protobuf <4.0.0dev ([#99](https://github.com/googleapis/python-deploy/issues/99)) ([5f58f57](https://github.com/googleapis/python-deploy/commit/5f58f5744097cfb9bfbe933e2e56bc198a0436b3))


### Documentation

* fix changelog header to consistent size ([#100](https://github.com/googleapis/python-deploy/issues/100)) ([d13fd2d](https://github.com/googleapis/python-deploy/commit/d13fd2dd4bd260879e9795174465639d5dcd4108))

## [1.2.0](https://github.com/googleapis/python-deploy/compare/v1.1.1...v1.2.0) (2022-05-06)


### Features

* Add support for Anthos worker pool ([#61](https://github.com/googleapis/python-deploy/issues/61)) ([f5105a4](https://github.com/googleapis/python-deploy/commit/f5105a425f4f164aa7db948b3c82e2aa59dd64ce))

## [1.1.1](https://github.com/googleapis/python-deploy/compare/v1.1.0...v1.1.1) (2022-03-05)


### Bug Fixes

* **deps:** require google-api-core>=1.31.5, >=2.3.2 ([#49](https://github.com/googleapis/python-deploy/issues/49)) ([248b59b](https://github.com/googleapis/python-deploy/commit/248b59b841ba0f665e63a7f99bd9adc55a7c9aa7))

## [1.1.0](https://github.com/googleapis/python-deploy/compare/v1.0.0...v1.1.0) (2022-02-26)


### Features

* add api key support ([#35](https://github.com/googleapis/python-deploy/issues/35)) ([aaa957f](https://github.com/googleapis/python-deploy/commit/aaa957f2673db673c3a8e38275d4689323ded044))


### Bug Fixes

* resolve DuplicateCredentialArgs error when using credentials_file ([9bd690d](https://github.com/googleapis/python-deploy/commit/9bd690d27c07159059aa26a86df44e304dc431fd))

## [1.0.0](https://www.github.com/googleapis/python-deploy/compare/v0.3.0...v1.0.0) (2021-11-01)


### Features

* bump release level to production/stable ([#3](https://www.github.com/googleapis/python-deploy/issues/3)) ([8bf3167](https://www.github.com/googleapis/python-deploy/commit/8bf31670c8a488d9c2eb39eae558e043e70d880e))


### Bug Fixes

* **deps:** drop packaging dependency ([17baf34](https://www.github.com/googleapis/python-deploy/commit/17baf34008aa7a2afffe8bba6d8cc6df6d064678))
* **deps:** require google-api-core >= 1.28.0 ([17baf34](https://www.github.com/googleapis/python-deploy/commit/17baf34008aa7a2afffe8bba6d8cc6df6d064678))


### Documentation

* list oneofs in docstring ([17baf34](https://www.github.com/googleapis/python-deploy/commit/17baf34008aa7a2afffe8bba6d8cc6df6d064678))

## [0.3.0](https://www.github.com/googleapis/python-deploy/compare/v0.2.0...v0.3.0) (2021-10-18)


### Features

* add trove classifier for python 3.10 ([#12](https://www.github.com/googleapis/python-deploy/issues/12)) ([4838541](https://www.github.com/googleapis/python-deploy/commit/48385418dbea54dee65432f5e0255f305c246bbe))


### Documentation

* fix docstring formatting ([#16](https://www.github.com/googleapis/python-deploy/issues/16)) ([27d0cbe](https://www.github.com/googleapis/python-deploy/commit/27d0cbe3603e459392480c641e08eb1cff839d4d))

## [0.2.0](https://www.github.com/googleapis/python-deploy/compare/v0.1.1...v0.2.0) (2021-10-08)


### Features

* add context manager support in client ([#9](https://www.github.com/googleapis/python-deploy/issues/9)) ([bdcf454](https://www.github.com/googleapis/python-deploy/commit/bdcf454b8d976004caa7ef5bcccf9f928cfbfe63))

## [0.1.1](https://www.github.com/googleapis/python-deploy/compare/v0.1.0...v0.1.1) (2021-09-30)


### Bug Fixes

* improper types in pagers generation ([699cbdc](https://www.github.com/googleapis/python-deploy/commit/699cbdcb91e93045c6c8bc4cfbd6fe92f59e739b))

## 0.1.0 (2021-09-27)


### Features

* generate v1 ([7435abf](https://www.github.com/googleapis/python-deploy/commit/7435abff524e45f2ed0f90f479f1ca5e9cba1730))

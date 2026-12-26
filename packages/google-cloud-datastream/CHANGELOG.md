# Changelog

[PyPI History][1]

[1]: https://pypi.org/project/google-cloud-datastream/#history

## [1.21.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.21.0...google-cloud-datastream-v1.21.1) (2026-12-26)


### Documentation

* drop redundant Supported Python Versions section from generated READMEs ([#19658](https://github.com/googleapis/google-cloud-python/issues/19658)) ([f097684](https://github.com/googleapis/google-cloud-python/commit/f09768472b8e17ba917c4f1d8f6e1ea7da36e07d))

## [1.21.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.20.0...google-cloud-datastream-v1.21.0) (2026-10-15)


### Features

* update API sources and regenerate ([#18699](https://github.com/googleapis/google-cloud-python/issues/18699)) ([1aa57db](https://github.com/googleapis/google-cloud-python/commit/1aa57db6309e47e1a0505be80ed0443d2ca5a4d0))

## [1.20.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.19.0...google-cloud-datastream-v1.20.0) (2026-10-01)


### Features

* declare Python3.15 support ([8775794](https://github.com/googleapis/google-cloud-python/commit/8775794508e17150023c8e7152543410014458bf))

## [1.19.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.18.0...google-cloud-datastream-v1.19.0) (2026-06-02)


### Features

* regenerate google-cloud-d packages (#17092) ([d49a2b9412b4ee9105125db36104a3e18344e0ad](https://github.com/googleapis/google-cloud-python/commit/d49a2b9412b4ee9105125db36104a3e18344e0ad))

## [1.18.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.17.0...google-cloud-datastream-v1.18.0) (2026-03-26)


### Features

* Allow Protobuf 7.x ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* update image to us-central1-docker.pkg.dev/cloud-sdk-librarian-prod/images-prod/python-librarian-generator@sha256:f5426423676c75008c2135037e7b98f78cbb99f78b3c46fe043b6897be92d836 ([3654fe76d755dd8db62ece81d5770ec58b3624df](https://github.com/googleapis/google-cloud-python/commit/3654fe76d755dd8db62ece81d5770ec58b3624df))


### Bug Fixes

* Require Python 3.9 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Require google-api-core >= 2.11.0 ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))
* Improve type checking ([1eb7c268482e55971966e284dac2cbeb903adcbb](https://github.com/googleapis/google-cloud-python/commit/1eb7c268482e55971966e284dac2cbeb903adcbb))

## [1.17.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.16.0...google-cloud-datastream-v1.17.0) (2026-01-08)


### Features

* auto-enable mTLS when supported certificates are detected ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))
* check Python and dependency versions in generated GAPICs ([c353aa5bcc937ef9399c8efc90492dadbcf01aa2](https://github.com/googleapis/google-cloud-python/commit/c353aa5bcc937ef9399c8efc90492dadbcf01aa2))

## [1.16.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.15.0...google-cloud-datastream-v1.16.0) (2025-10-16)


### Features

* Add support for Python 3.14  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))


### Bug Fixes

* Deprecate credentials_file argument  ([98ee71abc0f97c88239b50bf0e0827df19630def](https://github.com/googleapis/google-cloud-python/commit/98ee71abc0f97c88239b50bf0e0827df19630def))

## [1.15.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.14.1...google-cloud-datastream-v1.15.0) (2025-08-10)


### Features

* Add new field `mongodb_cluster` to message `DiscoverConnectionProfileRequest` ([7aed62d](https://github.com/googleapis/google-cloud-python/commit/7aed62d6a94d47c9e75ecfb2ec4a41c92b32578a))
* Add new field `mongodb_profile` to message `ConnectionProfile` ([7aed62d](https://github.com/googleapis/google-cloud-python/commit/7aed62d6a94d47c9e75ecfb2ec4a41c92b32578a))
* Add new field `project_id` to message `BigQueryDestinationConfig` ([7aed62d](https://github.com/googleapis/google-cloud-python/commit/7aed62d6a94d47c9e75ecfb2ec4a41c92b32578a))
* Add new field `psc_interface_config` to message `PrivateConnection` ([7aed62d](https://github.com/googleapis/google-cloud-python/commit/7aed62d6a94d47c9e75ecfb2ec4a41c92b32578a))
* Add new field `salesforce_org` to message `DiscoverConnectionProfileRequest` ([7aed62d](https://github.com/googleapis/google-cloud-python/commit/7aed62d6a94d47c9e75ecfb2ec4a41c92b32578a))
* Add new field `validate_only` to message `CreatePrivateConnectionRequest` ([7aed62d](https://github.com/googleapis/google-cloud-python/commit/7aed62d6a94d47c9e75ecfb2ec4a41c92b32578a))
* Add new field for server certificate  to message `OracleSslConfig` ([7aed62d](https://github.com/googleapis/google-cloud-python/commit/7aed62d6a94d47c9e75ecfb2ec4a41c92b32578a))
* Add new field for server certificate to message `PostgresqlSslConfig` ([7aed62d](https://github.com/googleapis/google-cloud-python/commit/7aed62d6a94d47c9e75ecfb2ec4a41c92b32578a))

## [1.14.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.14.0...google-cloud-datastream-v1.14.1) (2025-06-11)


### Documentation

* Update import statement example in README ([3d5bc37](https://github.com/googleapis/google-cloud-python/commit/3d5bc3782da6b37742ae83802de8a8b6db96fe29))

## [1.14.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.13.2...google-cloud-datastream-v1.14.0) (2025-03-27)


### Features

* A new field `blmt_config` is added to message `.google.cloud.datastream.v1.BigQueryDestinationConfig` ([8bdf223](https://github.com/googleapis/google-cloud-python/commit/8bdf223f1ec50b418776bf53f62da368a8e3c35d))
* A new field `mysql_gtid_position` is added to message `.google.cloud.datastream.v1.CdcStrategy` ([8bdf223](https://github.com/googleapis/google-cloud-python/commit/8bdf223f1ec50b418776bf53f62da368a8e3c35d))
* A new field `satisfies_pzi` is added to multiple messages. ([8bdf223](https://github.com/googleapis/google-cloud-python/commit/8bdf223f1ec50b418776bf53f62da368a8e3c35d))
* A new field `satisfies_pzs` is added to multiple messages. ([8bdf223](https://github.com/googleapis/google-cloud-python/commit/8bdf223f1ec50b418776bf53f62da368a8e3c35d))
* A new field `secret_manager_stored_password` is added to multiple messages ([8bdf223](https://github.com/googleapis/google-cloud-python/commit/8bdf223f1ec50b418776bf53f62da368a8e3c35d))
* A new message `BlmtConfig` is added ([8bdf223](https://github.com/googleapis/google-cloud-python/commit/8bdf223f1ec50b418776bf53f62da368a8e3c35d))
* A new message `MysqlGtidPosition` is added ([8bdf223](https://github.com/googleapis/google-cloud-python/commit/8bdf223f1ec50b418776bf53f62da368a8e3c35d))
* A new messages related to `SalesforceProfile` are added ([8bdf223](https://github.com/googleapis/google-cloud-python/commit/8bdf223f1ec50b418776bf53f62da368a8e3c35d))


### Documentation

* documentation improvements and changes for multiple fields ([8bdf223](https://github.com/googleapis/google-cloud-python/commit/8bdf223f1ec50b418776bf53f62da368a8e3c35d))

## [1.13.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.13.1...google-cloud-datastream-v1.13.2) (2025-03-15)


### Bug Fixes

* [Many APIs] Allow Protobuf 6.x ([feb5353](https://github.com/googleapis/google-cloud-python/commit/feb53532240bb70a94b359b519f0f41f95875a33))
* remove setup.cfg configuration for creating universal wheels ([#13659](https://github.com/googleapis/google-cloud-python/issues/13659)) ([59bfd42](https://github.com/googleapis/google-cloud-python/commit/59bfd42cf8a2eaeed696a7504890bce5aae815ce))

## [1.13.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.13.0...google-cloud-datastream-v1.13.1) (2025-02-18)


### Bug Fixes

* **deps:** Require grpc-google-iam-v1&gt;=0.14.0 ([16e14c8](https://github.com/googleapis/google-cloud-python/commit/16e14c8d547864360dcab45d90e9e55169204fc6))

## [1.13.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.12.0...google-cloud-datastream-v1.13.0) (2025-02-12)


### Features

* Add REST Interceptors which support reading metadata ([e92d527](https://github.com/googleapis/google-cloud-python/commit/e92d52797ffbce45d033eb81af24e0cad32baa55))
* Add support for reading selective GAPIC generation methods from service YAML ([e92d527](https://github.com/googleapis/google-cloud-python/commit/e92d52797ffbce45d033eb81af24e0cad32baa55))

## [1.12.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.11.0...google-cloud-datastream-v1.12.0) (2025-01-20)


### Features

* A new message `PostgresqlSslConfig` is added ([6fa4ff8](https://github.com/googleapis/google-cloud-python/commit/6fa4ff89f201cc5e3d5ae1dd4c7ced457745f5ef))


### Documentation

* A comment for field `name` in message `.google.cloud.datastream.v1.ConnectionProfile` is changed ([6fa4ff8](https://github.com/googleapis/google-cloud-python/commit/6fa4ff89f201cc5e3d5ae1dd4c7ced457745f5ef))
* A comment for field `name` in message `.google.cloud.datastream.v1.PrivateConnection` is changed ([6fa4ff8](https://github.com/googleapis/google-cloud-python/commit/6fa4ff89f201cc5e3d5ae1dd4c7ced457745f5ef))
* A comment for field `name` in message `.google.cloud.datastream.v1.Route` is changed ([6fa4ff8](https://github.com/googleapis/google-cloud-python/commit/6fa4ff89f201cc5e3d5ae1dd4c7ced457745f5ef))
* A comment for field `name` in message `.google.cloud.datastream.v1.Stream` is changed ([6fa4ff8](https://github.com/googleapis/google-cloud-python/commit/6fa4ff89f201cc5e3d5ae1dd4c7ced457745f5ef))
* A comment for field `name` in message `.google.cloud.datastream.v1.StreamObject` is changed ([6fa4ff8](https://github.com/googleapis/google-cloud-python/commit/6fa4ff89f201cc5e3d5ae1dd4c7ced457745f5ef))
* A comment for field `password` in message `.google.cloud.datastream.v1.OracleAsmConfig` is changed ([6fa4ff8](https://github.com/googleapis/google-cloud-python/commit/6fa4ff89f201cc5e3d5ae1dd4c7ced457745f5ef))
* A comment for message `OracleAsmConfig` is changed ([6fa4ff8](https://github.com/googleapis/google-cloud-python/commit/6fa4ff89f201cc5e3d5ae1dd4c7ced457745f5ef))

## [1.11.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.10.1...google-cloud-datastream-v1.11.0) (2024-12-12)


### Features

* A new field `append_only` is added to message `.google.cloud.datastream.v1.BigQueryDestinationConfig` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `binary_log_parser` is added to message `.google.cloud.datastream.v1.OracleSourceConfig` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `binary_log_position` is added to message `.google.cloud.datastream.v1.MysqlSourceConfig` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `gtid` is added to message `.google.cloud.datastream.v1.MysqlSourceConfig` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `last_recovery_time` is added to message `.google.cloud.datastream.v1.Stream` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `log_miner` is added to message `.google.cloud.datastream.v1.OracleSourceConfig` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `merge` is added to message `.google.cloud.datastream.v1.BigQueryDestinationConfig` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `oracle_asm_config` is added to message `.google.cloud.datastream.v1.OracleProfile` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `oracle_ssl_config` is added to message `.google.cloud.datastream.v1.OracleProfile` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `secret_manager_stored_password` is added to message `.google.cloud.datastream.v1.OracleProfile` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `sql_server_excluded_objects` is added to message `.google.cloud.datastream.v1.Stream` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `sql_server_identifier` is added to message `.google.cloud.datastream.v1.SourceObjectIdentifier` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `sql_server_profile` is added to message `.google.cloud.datastream.v1.ConnectionProfile` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `sql_server_rdbms` is added to message `.google.cloud.datastream.v1.DiscoverConnectionProfileRequest` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `sql_server_rdbms` is added to message `.google.cloud.datastream.v1.DiscoverConnectionProfileResponse` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new field `sql_server_source_config` is added to message `.google.cloud.datastream.v1.SourceConfig` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `AppendOnly` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `BinaryLogParser` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `BinaryLogPosition` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `CdcStrategy` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `Gtid` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `LogMiner` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `Merge` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `MysqlLogPosition` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `OracleAsmConfig` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `OracleScnPosition` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `OracleSslConfig` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `RunStreamRequest` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `SqlServerChangeTables` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `SqlServerColumn` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `SqlServerLsnPosition` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `SqlServerObjectIdentifier` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `SqlServerProfile` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `SqlServerRdbms` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `SqlServerSchema` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `SqlServerSourceConfig` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `SqlServerTable` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new message `SqlServerTransactionLogs` is added ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new method `RunStream` is added to service `Datastream` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A new value `WARNING` is added to enum `State` ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* Add support for opt-in debug logging ([19ed3be](https://github.com/googleapis/google-cloud-python/commit/19ed3bec7fcbc09aa5828180778ffc828d3eafa3))


### Bug Fixes

* Fix typing issue with gRPC metadata when key ends in -bin ([19ed3be](https://github.com/googleapis/google-cloud-python/commit/19ed3bec7fcbc09aa5828180778ffc828d3eafa3))


### Documentation

* A comment for field `dataset_id` in message `.google.cloud.datastream.v1.BigQueryDestinationConfig` is changed ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A comment for field `password` in message `.google.cloud.datastream.v1.MysqlProfile` is changed ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A comment for field `password` in message `.google.cloud.datastream.v1.OracleProfile` is changed ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A comment for field `password` in message `.google.cloud.datastream.v1.PostgresqlProfile` is changed ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A comment for field `requested_cancellation` in message `.google.cloud.datastream.v1.OperationMetadata` is changed ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A comment for field `state` in message `.google.cloud.datastream.v1.BackfillJob` is changed ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A comment for field `state` in message `.google.cloud.datastream.v1.Validation` is changed ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A comment for field `stream_large_objects` in message `.google.cloud.datastream.v1.OracleSourceConfig` is changed ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A comment for message `MysqlProfile` is changed ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))
* A comment for message `OracleProfile` is changed ([e3cdd49](https://github.com/googleapis/google-cloud-python/commit/e3cdd49f466bdec4e98fd14f9b49fa8e307d795d))

## [1.10.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.10.0...google-cloud-datastream-v1.10.1) (2024-10-31)


### Bug Fixes

* disable universe-domain validation ([53c951e](https://github.com/googleapis/google-cloud-python/commit/53c951e90ad1d702fa507495532086d5d2f6b3c0))

## [1.10.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.9.5...google-cloud-datastream-v1.10.0) (2024-10-24)


### Features

* Add support for Python 3.13 ([#13202](https://github.com/googleapis/google-cloud-python/issues/13202)) ([5b1f2f3](https://github.com/googleapis/google-cloud-python/commit/5b1f2f3a81ed171b643812e67a7ed179b9b703ea))

## [1.9.5](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.9.4...google-cloud-datastream-v1.9.5) (2024-07-30)


### Bug Fixes

* Retry and timeout values do not propagate in requests during pagination ([ba1064f](https://github.com/googleapis/google-cloud-python/commit/ba1064fd6a63ccbe8a390c0026f32c5772c728a5))

## [1.9.4](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.9.3...google-cloud-datastream-v1.9.4) (2024-07-08)


### Bug Fixes

* Allow Protobuf 5.x ([#12866](https://github.com/googleapis/google-cloud-python/issues/12866)) ([40e1810](https://github.com/googleapis/google-cloud-python/commit/40e18101eaaeefe4baa090c3b4f7a96209ea5735))

## [1.9.3](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.9.2...google-cloud-datastream-v1.9.3) (2024-03-05)


### Bug Fixes

* **deps:** Exclude google-auth 2.24.0 and 2.25.0 ([#12384](https://github.com/googleapis/google-cloud-python/issues/12384)) ([c69966f](https://github.com/googleapis/google-cloud-python/commit/c69966fa7aac2cba4e22513e4a053b3754f8ea5e))

## [1.9.2](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.9.1...google-cloud-datastream-v1.9.2) (2024-02-22)


### Bug Fixes

* [Many APIs] fix `ValueError` in `test__validate_universe_domain` ([#12282](https://github.com/googleapis/google-cloud-python/issues/12282)) ([b985096](https://github.com/googleapis/google-cloud-python/commit/b985096d43add8214172ff993e00293e6c8757cb))
* **deps:** [Many APIs] Require `google-api-core&gt;=1.34.1` ([#12306](https://github.com/googleapis/google-cloud-python/issues/12306)) ([1e787f2](https://github.com/googleapis/google-cloud-python/commit/1e787f2079ac41ce634c7b90f02a6597cecb64be))

## [1.9.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.9.0...google-cloud-datastream-v1.9.1) (2024-02-06)


### Bug Fixes

* Add google-auth as a direct dependency ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))
* Add staticmethod decorator to _get_client_cert_source and _get_api_endpoint ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))
* Resolve AttributeError 'Credentials' object has no attribute 'universe_domain' ([c721248](https://github.com/googleapis/google-cloud-python/commit/c721248accc77f0b1fba9605a65ea95a86f023a5))

## [1.9.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.8.0...google-cloud-datastream-v1.9.0) (2024-02-01)


### Features

* Allow users to explicitly configure universe domain ([#12239](https://github.com/googleapis/google-cloud-python/issues/12239)) ([8004d15](https://github.com/googleapis/google-cloud-python/commit/8004d15d9e6baa4dc5bc3f09d528e176d54d9ec5))

## [1.8.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.7.1...google-cloud-datastream-v1.8.0) (2023-12-07)


### Features

* Add support for python 3.12 ([b96013d](https://github.com/googleapis/google-cloud-python/commit/b96013d2c31e3602bb885bf8d7296cc49c3a4642))
* Introduce compatibility with native namespace packages ([b96013d](https://github.com/googleapis/google-cloud-python/commit/b96013d2c31e3602bb885bf8d7296cc49c3a4642))


### Bug Fixes

* Require proto-plus &gt;= 1.22.3 ([b96013d](https://github.com/googleapis/google-cloud-python/commit/b96013d2c31e3602bb885bf8d7296cc49c3a4642))
* Use `retry_async` instead of `retry` in async client ([b96013d](https://github.com/googleapis/google-cloud-python/commit/b96013d2c31e3602bb885bf8d7296cc49c3a4642))

## [1.7.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.7.0...google-cloud-datastream-v1.7.1) (2023-09-19)


### Documentation

* Minor formatting ([#11632](https://github.com/googleapis/google-cloud-python/issues/11632)) ([dbee08f](https://github.com/googleapis/google-cloud-python/commit/dbee08f2df63e1906ba13b0d3060eec5a80c79e2))

## [1.7.0](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.6.1...google-cloud-datastream-v1.7.0) (2023-07-24)


### Features

* Add precision and scale to MysqlColumn ([#11507](https://github.com/googleapis/google-cloud-python/issues/11507)) ([add1b35](https://github.com/googleapis/google-cloud-python/commit/add1b35b20865333affaf3b5c7b61622a9b98943))

## [1.6.1](https://github.com/googleapis/google-cloud-python/compare/google-cloud-datastream-v1.6.0...google-cloud-datastream-v1.6.1) (2023-07-05)


### Bug Fixes

* Add async context manager return types ([#11445](https://github.com/googleapis/google-cloud-python/issues/11445)) ([98bddda](https://github.com/googleapis/google-cloud-python/commit/98bdddafc821e2fc6e86a31965da0c46899aa229))

## [1.6.0](https://github.com/googleapis/python-datastream/compare/v1.5.1...v1.6.0) (2023-05-25)


### Features

* Max concurrent backfill tasks ([#168](https://github.com/googleapis/python-datastream/issues/168)) ([06a127b](https://github.com/googleapis/python-datastream/commit/06a127b42677c91e8d5297253fd973e35b4823cc))

## [1.5.1](https://github.com/googleapis/python-datastream/compare/v1.5.0...v1.5.1) (2023-03-23)


### Documentation

* Fix formatting of request arg in docstring ([#165](https://github.com/googleapis/python-datastream/issues/165)) ([e44614b](https://github.com/googleapis/python-datastream/commit/e44614bcc93cce5ef8219166bb76769ecd51f8a5))

## [1.5.0](https://github.com/googleapis/python-datastream/compare/v1.4.1...v1.5.0) (2023-02-17)


### Features

* Enable "rest" transport in Python for services supporting numeric enums ([#158](https://github.com/googleapis/python-datastream/issues/158)) ([c96a9ad](https://github.com/googleapis/python-datastream/commit/c96a9adaaae6d43b397438e717a7a0c5b11363b8))

## [1.4.1](https://github.com/googleapis/python-datastream/compare/v1.4.0...v1.4.1) (2023-01-20)


### Bug Fixes

* Add context manager return types ([a12a7e7](https://github.com/googleapis/python-datastream/commit/a12a7e7194f9e03e74511f26de6c63c18d920816))


### Documentation

* Add documentation for enums ([a12a7e7](https://github.com/googleapis/python-datastream/commit/a12a7e7194f9e03e74511f26de6c63c18d920816))

## [1.4.0](https://github.com/googleapis/python-datastream/compare/v1.3.0...v1.4.0) (2023-01-10)


### Features

* Add support for python 3.11 ([#150](https://github.com/googleapis/python-datastream/issues/150)) ([9a67ea8](https://github.com/googleapis/python-datastream/commit/9a67ea8a2474fb5061e2e87ba288435aea28c8bc))

## [1.3.0](https://github.com/googleapis/python-datastream/compare/v1.2.2...v1.3.0) (2022-12-15)


### Features

* Add support for `google.cloud.datastream.__version__` ([431698c](https://github.com/googleapis/python-datastream/commit/431698c65b2a937900c49a5f1c313253b68e2d7a))
* Add typing to proto.Message based class attributes ([431698c](https://github.com/googleapis/python-datastream/commit/431698c65b2a937900c49a5f1c313253b68e2d7a))


### Bug Fixes

* Add dict typing for client_options ([431698c](https://github.com/googleapis/python-datastream/commit/431698c65b2a937900c49a5f1c313253b68e2d7a))
* **deps:** Require google-api-core &gt;=1.34.0, >=2.11.0  ([34ff993](https://github.com/googleapis/python-datastream/commit/34ff993b57e64821be43a67a808e201aa60e1939))
* Drop usage of pkg_resources ([34ff993](https://github.com/googleapis/python-datastream/commit/34ff993b57e64821be43a67a808e201aa60e1939))
* Fix timeout default values ([34ff993](https://github.com/googleapis/python-datastream/commit/34ff993b57e64821be43a67a808e201aa60e1939))


### Documentation

* **samples:** Snippetgen handling of repeated enum field ([431698c](https://github.com/googleapis/python-datastream/commit/431698c65b2a937900c49a5f1c313253b68e2d7a))
* **samples:** Snippetgen should call await on the operation coroutine before calling result ([34ff993](https://github.com/googleapis/python-datastream/commit/34ff993b57e64821be43a67a808e201aa60e1939))

## [1.2.2](https://github.com/googleapis/python-datastream/compare/v1.2.1...v1.2.2) (2022-10-07)


### Bug Fixes

* **deps:** Allow protobuf 3.19.5 ([#140](https://github.com/googleapis/python-datastream/issues/140)) ([7665324](https://github.com/googleapis/python-datastream/commit/766532478952874ece0ce943f576a80a94f33e26))

## [1.2.1](https://github.com/googleapis/python-datastream/compare/v1.2.0...v1.2.1) (2022-10-03)


### Bug Fixes

* **deps:** Require protobuf >= 3.20.2 ([#138](https://github.com/googleapis/python-datastream/issues/138)) ([1963f81](https://github.com/googleapis/python-datastream/commit/1963f8190757769a04076f5174c252dc7162b786))

## [1.2.0](https://github.com/googleapis/python-datastream/compare/v1.1.1...v1.2.0) (2022-08-24)


### Features

* added support for BigQuery destination and PostgreSQL source types ([#124](https://github.com/googleapis/python-datastream/issues/124)) ([6eb26d1](https://github.com/googleapis/python-datastream/commit/6eb26d19f6c6098152885c46ea3cce29b199dae6))

## [1.1.1](https://github.com/googleapis/python-datastream/compare/v1.1.0...v1.1.1) (2022-08-11)


### Bug Fixes

* **deps:** allow protobuf < 5.0.0 ([#120](https://github.com/googleapis/python-datastream/issues/120)) ([5923fd3](https://github.com/googleapis/python-datastream/commit/5923fd3dd9b9b9489eaac120964cf2ad2b4dcadd))
* **deps:** require proto-plus >= 1.22.0 ([5923fd3](https://github.com/googleapis/python-datastream/commit/5923fd3dd9b9b9489eaac120964cf2ad2b4dcadd))

## [1.1.0](https://github.com/googleapis/python-datastream/compare/v1.0.2...v1.1.0) (2022-07-15)


### Features

* add audience parameter ([32ab62f](https://github.com/googleapis/python-datastream/commit/32ab62f92781afdbf102153532155364bb33bc94))


### Bug Fixes

* **deps:** require google-api-core>=1.32.0,>=2.8.0 ([#111](https://github.com/googleapis/python-datastream/issues/111)) ([32ab62f](https://github.com/googleapis/python-datastream/commit/32ab62f92781afdbf102153532155364bb33bc94))
* require python 3.7+ ([#113](https://github.com/googleapis/python-datastream/issues/113)) ([2200832](https://github.com/googleapis/python-datastream/commit/2200832c41f77b2f0956e03c34bb2d61788709a8))

## [1.0.2](https://github.com/googleapis/python-datastream/compare/v1.0.1...v1.0.2) (2022-06-03)


### Bug Fixes

* **deps:** require protobuf <4.0.0dev ([#100](https://github.com/googleapis/python-datastream/issues/100)) ([251b6b4](https://github.com/googleapis/python-datastream/commit/251b6b4bd215cd68b5aa72b529a15f0f94704471))


### Documentation

* fix changelog header to consistent size ([#101](https://github.com/googleapis/python-datastream/issues/101)) ([f3dc083](https://github.com/googleapis/python-datastream/commit/f3dc0837538cbd77869b49afb8b750314c068ddf))

## [1.0.1](https://github.com/googleapis/python-datastream/compare/v1.0.0...v1.0.1) (2022-05-06)


### Documentation

* fix type in docstring for map fields ([cb7249d](https://github.com/googleapis/python-datastream/commit/cb7249d165c28d6c4005313759282ce4f78966c8))

## [1.0.0](https://github.com/googleapis/python-datastream/compare/v0.4.2...v1.0.0) (2022-03-15)


### Features

* bump release level to production/stable ([05b5c87](https://github.com/googleapis/python-datastream/commit/05b5c875df8b6be6d5e9c6a89ffca017e0b5a160))

## [0.4.2](https://github.com/googleapis/python-datastream/compare/v0.4.1...v0.4.2) (2022-03-05)


### Bug Fixes

* **deps:** require google-api-core>=1.31.5, >=2.3.2 ([#76](https://github.com/googleapis/python-datastream/issues/76)) ([f29eba0](https://github.com/googleapis/python-datastream/commit/f29eba05290746af2cb84463ad505eb427e36d98))

## [0.4.1](https://github.com/googleapis/python-datastream/compare/v0.4.0...v0.4.1) (2022-02-26)


### Documentation

* add generated snippets ([#66](https://github.com/googleapis/python-datastream/issues/66)) ([75656c1](https://github.com/googleapis/python-datastream/commit/75656c11c8e9ff8e0ffc509476477db268aca08d))

## [0.4.0](https://github.com/googleapis/python-datastream/compare/v0.3.1...v0.4.0) (2022-02-03)


### Features

* add api key support ([#58](https://github.com/googleapis/python-datastream/issues/58)) ([88cf10a](https://github.com/googleapis/python-datastream/commit/88cf10a130116cbc199d6279b00959ad40946671))
* add datastream v1 ([#61](https://github.com/googleapis/python-datastream/issues/61)) ([28dab85](https://github.com/googleapis/python-datastream/commit/28dab85bf3b4ad937760d5219623793936e39731))


### Bug Fixes

* remove `FetchErrorsRequest` and `FetchErrorsResponse` ([28dab85](https://github.com/googleapis/python-datastream/commit/28dab85bf3b4ad937760d5219623793936e39731))
* remove `GcsFileFormat` and `SchemaFileFormat` ([28dab85](https://github.com/googleapis/python-datastream/commit/28dab85bf3b4ad937760d5219623793936e39731))
* remove `NoConnectivitySettings` ([28dab85](https://github.com/googleapis/python-datastream/commit/28dab85bf3b4ad937760d5219623793936e39731))

## [0.3.1](https://www.github.com/googleapis/python-datastream/compare/v0.3.0...v0.3.1) (2021-11-01)


### Bug Fixes

* **deps:** drop packaging dependency ([1ea0cb4](https://www.github.com/googleapis/python-datastream/commit/1ea0cb4ea38123cc737c5c82b28e093ec9943d8b))
* **deps:** require google-api-core >= 1.28.0 ([1ea0cb4](https://www.github.com/googleapis/python-datastream/commit/1ea0cb4ea38123cc737c5c82b28e093ec9943d8b))


### Documentation

* list oneofs in docstring ([1ea0cb4](https://www.github.com/googleapis/python-datastream/commit/1ea0cb4ea38123cc737c5c82b28e093ec9943d8b))

## [0.3.0](https://www.github.com/googleapis/python-datastream/compare/v0.2.0...v0.3.0) (2021-10-15)


### Features

* add support for python 3.10 ([#38](https://www.github.com/googleapis/python-datastream/issues/38)) ([52d43b4](https://www.github.com/googleapis/python-datastream/commit/52d43b486ff7af6b2ad8956b29a59f2b5e3605c8))

## [0.2.0](https://www.github.com/googleapis/python-datastream/compare/v0.1.3...v0.2.0) (2021-10-08)


### Features

* add context manager support in client ([#35](https://www.github.com/googleapis/python-datastream/issues/35)) ([fa36978](https://www.github.com/googleapis/python-datastream/commit/fa369789687993fff0359f22110951393c849e70))


### Bug Fixes

* add 'dict' annotation type to 'request' ([973c851](https://www.github.com/googleapis/python-datastream/commit/973c851b750768b8405c97d33ed4cfdd66d39d9a))
* improper types in pagers generation ([09eaafd](https://www.github.com/googleapis/python-datastream/commit/09eaafd1b695b10bfc2bb212974eff11da76782c))

## [0.1.3](https://www.github.com/googleapis/python-datastream/compare/v0.1.2...v0.1.3) (2021-08-30)


### Bug Fixes

* **datastream:** Change a few resource pattern variables from camelCase to snake_case ([#20](https://www.github.com/googleapis/python-datastream/issues/20)) ([296962a](https://www.github.com/googleapis/python-datastream/commit/296962abf8d0b8cda4f3e1e978262c8628f4b31e))

## [0.1.2](https://www.github.com/googleapis/python-datastream/compare/v0.1.1...v0.1.2) (2021-07-29)


### Bug Fixes

* enable self signed jwt for grpc ([#11](https://www.github.com/googleapis/python-datastream/issues/11)) ([a292c8d](https://www.github.com/googleapis/python-datastream/commit/a292c8d97ad80d30108731b32575e12e324c48b5))


### Documentation

* add Samples section to CONTRIBUTING.rst ([#7](https://www.github.com/googleapis/python-datastream/issues/7)) ([2159aa8](https://www.github.com/googleapis/python-datastream/commit/2159aa82a0f17398540e65c6167f728fd0b2981c))


### Miscellaneous Chores

* release as 0.1.2 ([#12](https://www.github.com/googleapis/python-datastream/issues/12)) ([15998c2](https://www.github.com/googleapis/python-datastream/commit/15998c223864ac8d6b2442f66ed42f19e1dc62ea))

## [0.1.1](https://www.github.com/googleapis/python-datastream/compare/v0.1.0...v0.1.1) (2021-07-21)


### Bug Fixes

* **deps:** pin 'google-{api,cloud}-core', 'google-auth' to allow 2.x versions ([#6](https://www.github.com/googleapis/python-datastream/issues/6)) ([641dbc7](https://www.github.com/googleapis/python-datastream/commit/641dbc792fa23b720fd29ccc8363ac90a260d76f))

## 0.1.0 (2021-06-30)


### Features

* generate v1alpha1 ([00ea8f3](https://www.github.com/googleapis/python-datastream/commit/00ea8f336ac805b73fadb8d48a2a8e2883b4a3e3))

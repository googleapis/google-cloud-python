# -*- coding: utf-8 -*-
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
from __future__ import annotations

from typing import MutableMapping, MutableSequence

import proto  # type: ignore

__protobuf__ = proto.module(
    package="google.cloud.universalledger.v1",
    manifest={
        "NoneValue",
        "KeySlot",
        "CurrencyValue",
        "QualifiedCurrencyValue",
        "AmountValue",
        "StringList",
        "Int64List",
        "AccountValue",
        "BoolList",
        "ContractValue",
        "DictValue",
        "ListValue",
        "RepeatedValue",
        "Value",
    },
)


class NoneValue(proto.Enum):
    r"""A singleton enumeration to represent the None value.

    Values:
        NONE_VALUE_UNSPECIFIED (0):
            The None value.
    """

    NONE_VALUE_UNSPECIFIED = 0


class KeySlot(proto.Enum):
    r"""An identifier of the slots which can hold keys on an account.

    Values:
        KEY_SLOT_UNSPECIFIED (0):
            The key slot is unspecified.
        KEY_SLOT_PRIMARY (1):
            The primary key slot.
        KEY_SLOT_ALTERNATE (2):
            The alternate key slot.
    """

    KEY_SLOT_UNSPECIFIED = 0
    KEY_SLOT_PRIMARY = 1
    KEY_SLOT_ALTERNATE = 2


class CurrencyValue(proto.Message):
    r"""Represents an amount of currency (i.e. money). Note that the
    denominated currency is not included in this message. The
    relevant currency is decided by the account that sends the
    transaction. Each account has a unique immutable currency
    associated to it.

    Attributes:
        value (int):
            Required. The number of minor units of the currency.

            This smallest valid denomination is referred to as "minor
            units" and is specified in `ISO
            4217 <https://www.iso.org/iso-4217-currency-codes.html>`__.
            As an example, for USD, the value will be the number of
            cents and for GBP it will be the number of pence. For the
            Japanese Yen which does not have a minor unit, it will be
            the number of Yen.
    """

    value: int = proto.Field(
        proto.INT64,
        number=1,
    )


class QualifiedCurrencyValue(proto.Message):
    r"""Represents a currency on the ledger, which is qualified by
    its Currency Operator.

    Attributes:
        operator_id (str):
            Required. The Currency Operator ID
            administering the currency.
    """

    operator_id: str = proto.Field(
        proto.STRING,
        number=1,
    )


class AmountValue(proto.Message):
    r"""Represents a denominated amount in a currency.

    Attributes:
        currency (google.cloud.universalledger_v1.types.QualifiedCurrencyValue):
            Required. The currency of the amount.
        amount_value (int):
            Required. The number of minor units of the
            currency.
    """

    currency: "QualifiedCurrencyValue" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="QualifiedCurrencyValue",
    )
    amount_value: int = proto.Field(
        proto.INT64,
        number=2,
    )


class StringList(proto.Message):
    r"""A list of strings.

    Attributes:
        values (MutableSequence[str]):
            Optional. The string values.
    """

    values: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=1,
    )


class Int64List(proto.Message):
    r"""A list of int64s.

    Attributes:
        values (MutableSequence[int]):
            Optional. The int64 values.
    """

    values: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=1,
    )


class AccountValue(proto.Message):
    r"""A reference to an account on the ledger.

    This reference is swapped out for a full ``gcul.Account`` object by
    the ledger's runtime. For more details, see the ```gcul.Account``
    class <https://docs.cloud.google.com/universal-ledger/reference/gculpy-language#account-class>`__
    in the GCULpy language reference.

    Attributes:
        account_id (str):
            Required. The account ID.
    """

    account_id: str = proto.Field(
        proto.STRING,
        number=1,
    )


class BoolList(proto.Message):
    r"""A list of booleans.

    Attributes:
        values (MutableSequence[bool]):
            Optional. The boolean values.
    """

    values: MutableSequence[bool] = proto.RepeatedField(
        proto.BOOL,
        number=1,
    )


class ContractValue(proto.Message):
    r"""Represents a contract reference.

    Attributes:
        contract_id (str):
            Required. The contract ID.
    """

    contract_id: str = proto.Field(
        proto.STRING,
        number=1,
    )


class DictValue(proto.Message):
    r"""Represents a dictionary value as parallel lists of keys and values.

    The ``keys`` and ``values`` lists must have the same length.
    Matching indices pair each key with its value; that is, ``keys[i]``
    maps to ``values[i]``.

    Dictionary entries preserve insertion order:

    - When passed as a contract constructor or method argument, entries
      are inserted in the order they appear in ``keys`` and ``values``.
    - When returned in ledger state queries, entries appear in the
      dictionary's insertion order.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        bool_keys (google.cloud.universalledger_v1.types.BoolList):
            Optional. A list of boolean keys.

            This field is a member of `oneof`_ ``keys``.
        string_keys (google.cloud.universalledger_v1.types.StringList):
            Optional. A list of string keys.

            This field is a member of `oneof`_ ``keys``.
        int64_keys (google.cloud.universalledger_v1.types.Int64List):
            Optional. A list of int64 keys.

            This field is a member of `oneof`_ ``keys``.
        generic_keys (google.cloud.universalledger_v1.types.RepeatedValue):
            Optional. A generic list of keys.

            This field is a member of `oneof`_ ``keys``.
        bool_values (google.cloud.universalledger_v1.types.BoolList):
            Optional. A list of boolean values.

            This field is a member of `oneof`_ ``values``.
        string_values (google.cloud.universalledger_v1.types.StringList):
            Optional. A list of string values.

            This field is a member of `oneof`_ ``values``.
        int64_values (google.cloud.universalledger_v1.types.Int64List):
            Optional. A list of int64 values.

            This field is a member of `oneof`_ ``values``.
        generic_values (google.cloud.universalledger_v1.types.RepeatedValue):
            Optional. A generic list of values as values.

            This field is a member of `oneof`_ ``values``.
    """

    bool_keys: "BoolList" = proto.Field(
        proto.MESSAGE,
        number=1,
        oneof="keys",
        message="BoolList",
    )
    string_keys: "StringList" = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="keys",
        message="StringList",
    )
    int64_keys: "Int64List" = proto.Field(
        proto.MESSAGE,
        number=3,
        oneof="keys",
        message="Int64List",
    )
    generic_keys: "RepeatedValue" = proto.Field(
        proto.MESSAGE,
        number=13,
        oneof="keys",
        message="RepeatedValue",
    )
    bool_values: "BoolList" = proto.Field(
        proto.MESSAGE,
        number=4,
        oneof="values",
        message="BoolList",
    )
    string_values: "StringList" = proto.Field(
        proto.MESSAGE,
        number=5,
        oneof="values",
        message="StringList",
    )
    int64_values: "Int64List" = proto.Field(
        proto.MESSAGE,
        number=6,
        oneof="values",
        message="Int64List",
    )
    generic_values: "RepeatedValue" = proto.Field(
        proto.MESSAGE,
        number=14,
        oneof="values",
        message="RepeatedValue",
    )


class ListValue(proto.Message):
    r"""A list of values.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        bool_values (google.cloud.universalledger_v1.types.BoolList):
            Optional. A list of boolean values.

            This field is a member of `oneof`_ ``values``.
        string_values (google.cloud.universalledger_v1.types.StringList):
            Optional. A list of string values.

            This field is a member of `oneof`_ ``values``.
        int64_values (google.cloud.universalledger_v1.types.Int64List):
            Optional. A list of int64 values.

            This field is a member of `oneof`_ ``values``.
        generic_values (google.cloud.universalledger_v1.types.RepeatedValue):
            Optional. A generic list of values.

            This field is a member of `oneof`_ ``values``.
    """

    bool_values: "BoolList" = proto.Field(
        proto.MESSAGE,
        number=1,
        oneof="values",
        message="BoolList",
    )
    string_values: "StringList" = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="values",
        message="StringList",
    )
    int64_values: "Int64List" = proto.Field(
        proto.MESSAGE,
        number=3,
        oneof="values",
        message="Int64List",
    )
    generic_values: "RepeatedValue" = proto.Field(
        proto.MESSAGE,
        number=8,
        oneof="values",
        message="RepeatedValue",
    )


class RepeatedValue(proto.Message):
    r"""A generic list of values.

    Attributes:
        values (MutableSequence[google.cloud.universalledger_v1.types.Value]):
            Optional. The values in the list.
    """

    values: MutableSequence["Value"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="Value",
    )


class Value(proto.Message):
    r"""A concrete value of some type.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        none_value (google.cloud.universalledger_v1.types.NoneValue):
            Optional. Represents a None value.

            This field is a member of `oneof`_ ``value``.
        bool_value (bool):
            Optional. A boolean value.

            This field is a member of `oneof`_ ``value``.
        int64_value (int):
            Optional. An int64 value.

            This field is a member of `oneof`_ ``value``.
        string_value (str):
            Optional. A string value.

            This field is a member of `oneof`_ ``value``.
        dict_value (google.cloud.universalledger_v1.types.DictValue):
            Optional. A dictionary value.

            This field is a member of `oneof`_ ``value``.
        contract_value (google.cloud.universalledger_v1.types.ContractValue):
            Optional. A contract reference.

            This field is a member of `oneof`_ ``value``.
        list_value (google.cloud.universalledger_v1.types.ListValue):
            Optional. A list value.

            This field is a member of `oneof`_ ``value``.
        qualified_currency_value (google.cloud.universalledger_v1.types.QualifiedCurrencyValue):
            Optional. A qualified currency value.

            This field is a member of `oneof`_ ``value``.
        account_value (google.cloud.universalledger_v1.types.AccountValue):
            Optional. An account value.

            This field is a member of `oneof`_ ``value``.
        amount_value (google.cloud.universalledger_v1.types.AmountValue):
            Optional. An amount value.

            This field is a member of `oneof`_ ``value``.
    """

    none_value: "NoneValue" = proto.Field(
        proto.ENUM,
        number=1,
        oneof="value",
        enum="NoneValue",
    )
    bool_value: bool = proto.Field(
        proto.BOOL,
        number=2,
        oneof="value",
    )
    int64_value: int = proto.Field(
        proto.INT64,
        number=3,
        oneof="value",
    )
    string_value: str = proto.Field(
        proto.STRING,
        number=4,
        oneof="value",
    )
    dict_value: "DictValue" = proto.Field(
        proto.MESSAGE,
        number=6,
        oneof="value",
        message="DictValue",
    )
    contract_value: "ContractValue" = proto.Field(
        proto.MESSAGE,
        number=7,
        oneof="value",
        message="ContractValue",
    )
    list_value: "ListValue" = proto.Field(
        proto.MESSAGE,
        number=8,
        oneof="value",
        message="ListValue",
    )
    qualified_currency_value: "QualifiedCurrencyValue" = proto.Field(
        proto.MESSAGE,
        number=9,
        oneof="value",
        message="QualifiedCurrencyValue",
    )
    account_value: "AccountValue" = proto.Field(
        proto.MESSAGE,
        number=10,
        oneof="value",
        message="AccountValue",
    )
    amount_value: "AmountValue" = proto.Field(
        proto.MESSAGE,
        number=11,
        oneof="value",
        message="AmountValue",
    )


__all__ = tuple(sorted(__protobuf__.manifest))

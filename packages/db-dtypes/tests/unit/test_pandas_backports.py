# Copyright 2024 Google LLC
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

import datetime

import numpy
import pandas.core.arraylike

import db_dtypes
from db_dtypes import pandas_backports


def test_opsmixin_enables_datetime_array_comparisons():
    early_dates = db_dtypes.DateArray(
        [datetime.date(2024, 1, 15), datetime.date(2024, 1, 16)]
    )
    cutoff_date = datetime.date(2024, 1, 16)

    is_before = early_dates < cutoff_date

    assert issubclass(db_dtypes.DateArray, pandas.core.arraylike.OpsMixin)
    assert pandas_backports.OpsMixin is pandas.core.arraylike.OpsMixin
    numpy.testing.assert_array_equal(is_before, numpy.array([True, False]))

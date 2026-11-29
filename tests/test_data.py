"""The committed data files must always pass validation."""

import validate


def test_published_data_is_valid():
    assert validate.validate() == []

#
# Copyright 2026 Semantic Data Charter Foundation
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
"""
An error on a cluster cannot be covered by an ExceptionalValue.

An ExceptionalValue goes in the parent of the element in error. When the element in error is a cluster (an XSD 1.1
assertion that requires a member, say), that parent is a cluster or the record itself, whose content model has no
place for one. Recovery reports such an error as unrecoverable instead of inserting an ExceptionalValue the schema
refuses.
"""
from pathlib import Path

import pytest

from sdcvalidator import SDC4UnrecoverableError, SDC4Validator
from sdcvalidator.xsd11_restriction import build_xsd11_schema

SUITE = Path(__file__).resolve().parents[1] / "conformance"
MODEL = SUITE / "models" / "halvorsen-torvale-order" / "dm-cq1fjrvyn0fxl1kyk9y3kr1w.xsd"
REFERENCE = {"https://semanticdatacharter.com/ns/sdc4/sdc4.xsd": str(SUITE / "reference" / "sdc4.xsd")}


@pytest.fixture(scope="module")
def validator():
    return SDC4Validator(build_xsd11_schema(str(MODEL), uri_mapper=REFERENCE))


def test_an_assertion_on_a_cluster_is_unrecoverable(validator):
    result = validator.recover(str(SUITE / "cases" / "halvorsen-torvale-order" / "m-assertion.xml"))
    assert not result.ok
    assert result.recoveries == []
    assert [e.path.rsplit("}", 1)[-1] for e in result.unrecoverable] == ["ms-i7a87peygfjohxwfk5urd3q8"]


def test_validate_with_recovery_refuses_it(validator):
    with pytest.raises(SDC4UnrecoverableError):
        validator.validate_with_recovery(str(SUITE / "cases" / "halvorsen-torvale-order" / "m-assertion.xml"))


def test_a_value_inside_a_component_of_the_same_model_still_recovers(validator):
    result = validator.recover(str(SUITE / "cases" / "halvorsen-torvale-order" / "m-maxinclusive.xml"))
    assert result.ok and result.recoveries and all(r.inserted for r in result.recoveries)
    report = validator.validate_and_report(result.tree.getroot()) if hasattr(validator, "validate_and_report") else None
    if report is not None:
        assert report["structural_error_count"] == 0

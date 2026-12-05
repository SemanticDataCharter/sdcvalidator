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
4.7.0: a schema loaded from a file reads local files only, and a record read from a file must not
have a DOCTYPE.
"""
import shutil
from pathlib import Path

import pytest

from sdcvalidator import (BUNDLED_REFERENCE_MODEL, REFERENCE_MODEL_URL, SDC4DoctypeError, SDC4Validator,
                          load_schema)
from sdcvalidator.loading import reference_model_mapper

SUITE = Path(__file__).resolve().parents[1] / "conformance"
MODEL = SUITE / "models" / "halvorsen-order" / "dm-h8bttbt9afwzf9zs4jhae566.xsd"
VALID = SUITE / "cases" / "halvorsen-order" / "valid-1.xml"


def test_the_bundled_reference_model_is_the_published_one():
    assert BUNDLED_REFERENCE_MODEL.read_bytes() == (SUITE / "reference" / "sdc4.xsd").read_bytes()


def test_a_published_model_loads_with_the_bundled_reference_model(tmp_path):
    model = tmp_path / MODEL.name
    shutil.copy(MODEL, model)
    assert reference_model_mapper(model)(REFERENCE_MODEL_URL) == str(BUNDLED_REFERENCE_MODEL)
    assert SDC4Validator(model, validation="lax").validate(VALID).is_valid


def test_a_reference_model_beside_the_model_is_preferred(tmp_path):
    model = tmp_path / MODEL.name
    shutil.copy(MODEL, model)
    shutil.copy(BUNDLED_REFERENCE_MODEL, tmp_path / "sdc4.xsd")
    assert reference_model_mapper(model)(REFERENCE_MODEL_URL) == str(tmp_path / "sdc4.xsd")
    assert SDC4Validator(model, validation="lax").validate(VALID).is_valid


def test_other_urls_are_left_alone():
    assert reference_model_mapper(MODEL)("https://example.invalid/x.xsd") == "https://example.invalid/x.xsd"


def test_a_schema_that_includes_anything_over_the_network_is_refused(tmp_path):
    xsd = tmp_path / "remote.xsd"
    xsd.write_text('<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">'
                   '<xs:include schemaLocation="https://example.invalid/other.xsd"/></xs:schema>')
    with pytest.raises(Exception) as caught:
        load_schema(xsd, validation="lax")
    assert "block access to remote resource" in str(caught.value)


@pytest.mark.parametrize("prolog", [
    "<!DOCTYPE r>",
    '<!DOCTYPE r [<!ENTITY a "aaa">]>',
    '<!DOCTYPE r [<!ENTITY a SYSTEM "file:///etc/passwd">]>',
    '<!DOCTYPE r SYSTEM "https://example.invalid/r.dtd">',
], ids=["bare", "internal-entity", "file-entity", "external-dtd"])
def test_a_record_with_a_doctype_is_refused(tmp_path, prolog):
    text = VALID.read_text(encoding="utf-8")
    head, rest = text.split("?>", 1)
    record = tmp_path / "record.xml"
    record.write_text(f"{head}?>{prolog}{rest}", encoding="utf-8")
    validator = SDC4Validator(MODEL, validation="lax")
    for call in (validator.validate, validator.recover, validator.validate_and_report):
        with pytest.raises(SDC4DoctypeError):
            call(str(record))


def test_a_record_without_a_doctype_is_read(tmp_path):
    assert SDC4Validator(MODEL, validation="lax").validate(str(VALID)).is_valid

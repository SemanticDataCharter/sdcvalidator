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
4.7.0: recovery accounts for every error in a value and locates repeated elements by position.

- A value that fails in more than one element gets one ExceptionalValue that covers them all;
  the Recovery lists every failing element in `paths`.
- An element with same-named siblings is located by the position xmlschema reports (`name[2]`).
- Element names are read from Clark, prefixed and bare paths alike.
- Every error is covered or unrecoverable; a count that disagrees refuses the record.
"""
import logging
from pathlib import Path

import pytest
import xmlschema
from xml.etree import ElementTree as ET
from xmlschema import XMLResource

from sdcvalidator import RecoveryResult, SDC4Validator
from sdcvalidator.paths import find, local_name
from sdcvalidator.xsd11_restriction import build_xsd11_schema

SUITE = Path(__file__).resolve().parents[1] / "conformance"
MODEL = SUITE / "models" / "halvorsen-order" / "dm-h8bttbt9afwzf9zs4jhae566.xsd"
VALID = SUITE / "cases" / "halvorsen-order" / "valid-1.xml"
REFERENCE = {"https://semanticdatacharter.com/ns/sdc4/sdc4.xsd": str(SUITE / "reference" / "sdc4.xsd")}
ANCHOR = "<label>Line Extension Total Amount</label>"
SDC4 = "https://semanticdatacharter.com/ns/sdc4/"


@pytest.fixture(scope="module")
def validator():
    schema = build_xsd11_schema(str(MODEL), validation="lax", uri_mapper=lambda url: REFERENCE.get(url, url))
    return SDC4Validator(schema, validation="lax")


def reference_range(n, is_normal="true", included=("true", "true")):
    return (f"<sdc4:ReferenceRange><label>Range {n}</label><definition>d{n}</definition>"
            f"<interval><label>Interval {n}</label><lower_included>{included[0]}</lower_included>"
            f"<upper_included>{included[1]}</upper_included><lower_bounded>false</lower_bounded>"
            f"<upper_bounded>false</upper_bounded></interval><is-normal>{is_normal}</is-normal></sdc4:ReferenceRange>")


def record(tmp_path, *ranges):
    text = VALID.read_text(encoding="utf-8")
    assert text.count(ANCHOR) == 1
    path = tmp_path / "record.xml"
    path.write_text(text.replace(ANCHOR, ANCHOR + "".join(ranges)), encoding="utf-8")
    return XMLResource(str(path))


def ranges_in(result):
    return [el for el in result.tree.getroot().iter(f"{{{SDC4}}}ReferenceRange")]


def has_ev(el, code="INV"):
    return el.find(f"{{{SDC4}}}{code}") is not None


class TestRepeatedElements:
    def test_a_failure_in_the_second_is_recovered_in_the_second(self, validator, tmp_path):
        result = validator.recover(record(tmp_path, reference_range(1), reference_range(2, "maybe")))
        assert result.ok
        assert len(result.recoveries) == 1 and result.recoveries[0].path.endswith("ReferenceRange[2]/is-normal")
        first, second = ranges_in(result)
        assert has_ev(second) and not has_ev(first)

    def test_a_failure_in_the_first_is_recovered_in_the_first(self, validator, tmp_path):
        result = validator.recover(record(tmp_path, reference_range(1, "maybe"), reference_range(2)))
        assert result.ok
        first, second = ranges_in(result)
        assert has_ev(first) and not has_ev(second)

    def test_find_honours_the_index_and_refuses_an_ambiguous_step(self):
        root = ET.fromstring('<r xmlns="urn:t"><w><v>1</v></w><w><v>2</v></w></r>')
        assert find(root, "/{urn:t}r/{urn:t}w[2]/{urn:t}v").text == "2"
        assert find(root, "/{urn:t}r/{urn:t}w/{urn:t}v") is None
        assert find(root, "/{urn:t}r/{urn:t}w[3]/{urn:t}v") is None


class TestOneValueFailingInTwoElements:
    def test_one_exceptional_value_covers_both(self, validator, tmp_path):
        source = record(tmp_path, reference_range(1, included=("maybe", "perhaps")))
        assert len(validator.validate(source).semantic_errors) == 2
        result = validator.recover(source)
        assert result.ok
        assert len(result.recoveries) == 1
        rec = result.recoveries[0]
        assert [local_name(p) for p in rec.paths] == ["lower_included", "upper_included"]
        assert rec.path == rec.paths[0] and rec.inserted and rec.code == "INV"
        assert rec.reason.count(";") == 1
        interval = ranges_in(result)[0].find("interval")
        assert len([c for c in interval if c.tag == f"{{{SDC4}}}INV"]) == 1

    @pytest.mark.parametrize("ranges", [
        (reference_range(1, "maybe", ("maybe", "perhaps")), reference_range(2, "maybe")),
        (reference_range(1, "maybe"), reference_range(2, "maybe")),
        (reference_range(1, "true", ("x", "true")),),
    ])
    def test_every_error_is_accounted_for(self, validator, tmp_path, ranges):
        source = record(tmp_path, *ranges)
        errors = validator.validate(source).semantic_errors
        result = validator.recover(source)
        assert sum(len(r.paths) for r in result.recoveries) + len(result.unrecoverable) == len(errors)


class TestAccounting:
    def test_a_count_that_disagrees_refuses_and_logs_without_raising(self, caplog):
        errors = [object(), object()]
        result = RecoveryResult(tree=ET.ElementTree(ET.Element("r")))
        with caplog.at_level(logging.ERROR, logger="sdcvalidator.validator"):
            SDC4Validator._account(result, errors, covered=[errors[0]])
        assert not result.ok
        assert result.unrecoverable == [errors[1]]
        assert "accounted for 1 of 2 errors" in caplog.text

    def test_a_count_that_agrees_changes_nothing(self):
        errors = [object()]
        result = RecoveryResult(tree=ET.ElementTree(ET.Element("r")))
        SDC4Validator._account(result, errors, covered=errors)
        assert result.ok and result.unrecoverable == []


class TestElementNames:
    @pytest.mark.parametrize("path, name", [
        ("/{https://semanticdatacharter.com/ns/sdc4/}dm-x/{https://semanticdatacharter.com/ns/sdc4/}ms-y/label", "label"),
        ("/{urn:qualified}r/{urn:qualified}w/{urn:qualified}label", "label"),
        ("/sdc4:dm-x/sdc4:ms-y[2]/act", "act"),
        ("/{urn:t}r/{urn:t}w[2]/{urn:t}vtb[1]", "vtb"),
        ("/dm-x/xdstring-value", "xdstring-value"),
    ])
    def test_the_local_name_from_any_path_form(self, path, name):
        assert local_name(path) == name

    def test_a_label_error_with_namespace_qualified_elements_is_unrecoverable(self):
        xsd = '''<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" targetNamespace="urn:q"
                   elementFormDefault="qualified">
          <xs:element name="r"><xs:complexType><xs:sequence><xs:element name="w"><xs:complexType><xs:sequence>
            <xs:element name="label" type="xs:string" fixed="L"/><xs:element name="v" type="xs:integer"/>
          </xs:sequence></xs:complexType></xs:element></xs:sequence></xs:complexType></xs:element></xs:schema>'''
        v = SDC4Validator(xmlschema.XMLSchema11(xsd), check_sdc4_compliance=False, validation="lax")
        root = ET.fromstring('<r xmlns="urn:q"><w><label>WRONG</label><v>1</v></w></r>')
        result = v.recover(root)
        assert not result.ok and result.recoveries == []
        assert local_name(result.unrecoverable[0].path) == "label"

    def test_a_label_error_in_a_published_model_is_unrecoverable(self, validator, tmp_path):
        text = VALID.read_text(encoding="utf-8").replace(ANCHOR, "<label>Not The Label</label>")
        path = tmp_path / "label.xml"
        path.write_text(text, encoding="utf-8")
        result = validator.recover(XMLResource(str(path)))
        assert not result.ok and result.recoveries == []


class TestReportIncludesEveryError:
    def test_an_error_no_exceptional_value_covers_is_in_the_report(self, validator, tmp_path):
        text = VALID.read_text(encoding="utf-8").replace(ANCHOR, "<label>Not The Label</label>")
        path = tmp_path / "label.xml"
        path.write_text(text, encoding="utf-8")
        report = validator.validate_and_report(XMLResource(str(path)))
        assert len(report["errors"]) == report["error_count"] == 1
        assert report["errors"][0]["exceptional_value_type"] is None
        assert report["exceptional_value_type_counts"] == {}

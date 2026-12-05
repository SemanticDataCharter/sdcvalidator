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
Loading schemas and records from files without the network.

A schema loaded from a path reads local files only. Every SDC4 data model includes the reference
model by its published URL (https://semanticdatacharter.com/ns/sdc4/sdc4.xsd); that URL resolves
to a ``sdc4.xsd`` beside the model when there is one (SDCStudio's packages and generated apps
carry it), and otherwise to the copy bundled in this package. A schema that includes or imports
anything over the network is refused.

A record read from a path is refused if it has a DOCTYPE: SDC4 records never carry one, and a
DTD is where entity expansion and external entities come from.
"""
from pathlib import Path
from typing import Callable, Union
from xml.parsers import expat

from xmlschema import XMLSchema11

from .exceptions import SDC4DoctypeError
from .xsd11_restriction import build_xsd11_schema

REFERENCE_MODEL_URL = 'https://semanticdatacharter.com/ns/sdc4/sdc4.xsd'
#: The reference model bundled with sdcvalidator, byte-identical to the published one.
BUNDLED_REFERENCE_MODEL = Path(__file__).resolve().parent / 'reference' / 'sdc4.xsd'


def reference_model_mapper(schema_path: Union[str, Path]) -> Callable[[str], str]:
    """A ``uri_mapper`` that resolves the reference model's URL to a local file, leaving other URLs as they are."""
    beside = Path(schema_path).resolve().parent / 'sdc4.xsd'
    local = beside if beside.is_file() else BUNDLED_REFERENCE_MODEL

    def mapper(url: str) -> str:
        return str(local) if url == REFERENCE_MODEL_URL else url

    return mapper


def load_schema(schema_path: Union[str, Path], validation: str = 'strict') -> XMLSchema11:
    """Build a model's schema from a file, reading local files only (``allow='local'``)."""
    return build_xsd11_schema(str(schema_path), validation=validation,
                              uri_mapper=reference_model_mapper(schema_path), allow='local')


def refuse_doctype(record_path: Union[str, Path]) -> None:
    """Raise SDC4DoctypeError if the record at ``record_path`` has a DOCTYPE; parse errors are left to the reader."""
    parser = expat.ParserCreate()

    def doctype(*_args):
        raise SDC4DoctypeError(f"{record_path}: a record must not have a DOCTYPE")

    parser.StartDoctypeDeclHandler = doctype
    try:
        with open(record_path, 'rb') as f:
            parser.ParseFile(f)
    except expat.ExpatError:
        pass

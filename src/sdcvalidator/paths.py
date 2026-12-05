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
Element paths as xmlschema reports them: Clark notation (``/{uri}local/...``), with a position index
(``name[2]``) on a step whose element has siblings of the same name. A namespace URI holds slashes,
so a path is read step by step, never split on ``/``.
"""
import re
from typing import List, Optional, Tuple
from xml.etree import ElementTree as ET

# One step: an optional {uri} or prefix, the local name, and an optional [n].
_STEP = re.compile(r'(\{[^}]*\}[^/\[]+|[^/\[]+)(?:\[(\d+)\])?')


def steps(path: str) -> List[Tuple[str, Optional[int]]]:
    """The steps of a path, as (name, position) pairs; position is None when the step has no index."""
    return [(name, int(pos) if pos else None) for name, pos in _STEP.findall(path or '')]


def local_name(path: Optional[str]) -> Optional[str]:
    """The local name of the element a path ends at, without its namespace, prefix, or position."""
    parts = steps(path or '')
    if not parts:
        return None
    name = parts[-1][0]
    if name.startswith('{'):
        name = name[name.index('}') + 1:]
    elif ':' in name:
        name = name.split(':', 1)[1]
    return name or None


def find(root: ET.Element, path: str) -> Optional[ET.Element]:
    """
    The element a Clark-form path names, or None.

    A step with a position index takes that sibling. A step without one must match exactly one
    child, so a path that does not name a single element gives None rather than a guess.
    """
    parts = steps(path)
    if not parts:
        return None
    if parts[0][0] == root.tag and parts[0][1] in (None, 1):
        parts = parts[1:]
    current = root
    for name, pos in parts:
        matches = [child for child in current if child.tag == name]
        if pos is not None:
            if pos < 1 or pos > len(matches):
                return None
            current = matches[pos - 1]
        elif len(matches) == 1:
            current = matches[0]
        else:
            return None
    return current

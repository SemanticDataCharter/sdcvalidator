# Changelog

All notable changes to `sdcvalidator` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and this project adheres to
semantic versioning.

## [Unreleased]

## [4.7.1] - 2026-12-09

### Fixed
- Recovery no longer places an ExceptionalValue where the schema refuses one. An error on a cluster (an XSD 1.1
  assertion that requires a member, for one) has a cluster or the record as the parent an ExceptionalValue would go
  in, and neither can hold one; recovery used to insert an INV there and report the record recovered, though the
  result failed validation. Such an error is now unrecoverable: `recover()` lists it and `validate_with_recovery`
  raises `SDC4UnrecoverableError`. The conformance case `halvorsen-torvale-order/m-assertion` now expects the refusal.

## [4.7.0] - 2026-12-05

### Changed

- **Recovery accounts for every error in a value.** A value that fails in more than one element (an
  interval's bounds, a temporal value's parts) gets one ExceptionalValue that covers them all, as
  the reference model allows one per value; `Recovery.paths` lists every failing element and
  `Recovery.reason` every reason (`path` stays the first). When the codes differ the ExceptionalValue
  is `INV`. `recover()` checks that every error is either in a recovery's `paths` or in
  `unrecoverable`; a count that disagrees refuses the record (logged, never raised).
- **Repeated elements are located by position.** An element with same-named siblings is found by the
  position xmlschema reports (`ReferenceRange[2]`), so a failure in one of them is recovered in that
  one. A path step that does not name a single element is never guessed.
- **Element names are read the same way from every path form** (Clark, prefixed, bare), by one
  helper (`sdcvalidator.paths`), so the structural-element check holds for namespace-qualified
  elements too.
- `validate_and_report()["errors"]` and `iter_errors_with_mapping()` include errors no
  ExceptionalValue can cover, with `exceptional_value_type` None (they were in `semantic_errors`
  only).
- **Schemas load from local files only.** `SDC4Validator(path)` (and the CLI and MCP server, which use
  it) builds the schema with `allow='local'`. The reference model's URL
  (`https://semanticdatacharter.com/ns/sdc4/sdc4.xsd`) resolves to a `sdc4.xsd` beside the model when
  there is one, and otherwise to the copy now bundled with sdcvalidator (byte-identical to the
  published one), so validation never needs the network. A schema that includes or imports anything
  over the network is refused. Schemas you build yourself and pass in are unchanged; `load_schema()`
  gives you the same behaviour.
- **A record read from a file must not have a DOCTYPE.** SDC4 records never carry one; it is refused
  with `SDC4DoctypeError` before parsing, and namespace prefixes are read with xmlschema's defused
  parser.

### Added

- **16 conformance cases**: `m-two-in-one-value` and `m-repeat-second` for each model, 167 in all.
  Each expected recovery gains `paths`; the expectations are otherwise unchanged.

## [4.6.3] - 2026-10-31

### Fixed

- **ExceptionalValue codes follow the rule table again.** The mapper matched xmlschema's English error
  messages, and when xmlschema's wording changed ("value must be one of [...]", "value doesn't match
  any pattern of [...]", "value length cannot be greater than ..."), every facet violation fell
  through to `NI`. It now decides from the constraint xmlschema reports as having failed
  (`error.validator`), which does not depend on wording: a value outside its enumeration is `OTH`; a
  pattern, length, range or digits violation, a built-in type's own range, an assertion and a fixed
  value are `INV`. Type errors stay `INV`, structural elements stay untaggable, and the wording rules
  remain as the fallback for anything the constraint does not decide. Recovered records now carry
  these codes. `tests/test_error_mapping_by_constraint.py` covers each.

### Added

- **31 conformance cases** found from the schema: values breaking a length, range or pattern facet,
  and a record failing an assertion, 151 cases in all. The suite's expectations change with the fix
  above; implementations conforming to 4.6.2 must meet the new ones.

## [4.6.2] - 2026-10-31

### Added

- **A conformance suite** (`conformance/`): 120 cases over eight published business-document models,
  each a real or deliberately broken Governed Data Record with sdcvalidator's expected result (verdict,
  errors by path and tier, ExceptionalValue codes, recovery outcome, recovered record). Any other
  implementation of SDC4 validation must reproduce it. `tests/test_conformance.py` fails when
  sdcvalidator's own results change, so a change to what "valid" means is always deliberate. Not part
  of the installed package.

## [4.6.1] - 2026-10-25

### Security
- Rebuilt with pip 26.2.2 pinned by hash in CI and the release job (the eMudhra/emSign CA compromise: pip before 26.2.2 trusts the compromised root through its vendored certifi). No change to the package.

## [4.6.0] - 2026-10-24

### Added

- **`SDC4Validator.recover()`** returns a `RecoveryResult`: the recovered tree, a `Recovery` for each value covered
  (the element's path, the ISO 21090 code and name, the reason it failed, and whether the ExceptionalValue was
  inserted now or was already in the record), and the errors no ExceptionalValue covers (`unrecoverable`). The reason
  a value failed is data here, not only an XML comment. `Recovery`, `RecoveryResult` and `SDC4UnrecoverableError` are
  exported.

### Changed

- **ExceptionalValues already in a record are kept.** `validate_with_recovery()` and `save_recovered_xml()` now
  default to `remove_existing_ev=False`. Those written where the record was made (Asked and Refused, Masked, Not
  Asked) are data: removing them, then re-inserting only for values that failed, lost why a value was missing whenever
  any other value in the record failed. A value whose element already carries one is covered by it, and recovery
  never inserts a second ExceptionalValue into one value. Pass `remove_existing_ev=True` for the old behavior.
- **An error recovery cannot cover is raised, not skipped.** `validate_with_recovery()` raises
  `SDC4UnrecoverableError` (with the errors) where it used to log a warning and return the record as recovered, with an
  invalid value nobody had marked. A caller that catches exceptions and keeps the original XML, as the SDCStudio
  generated-application templates do, now fails safe. The existing recovery test had such an error (a units label
  that does not match its fixed value) and passed only because it was skipped; its instance is corrected.

Found while building `sdc-mapper`, which reports every Exceptional Value a record carries and needs them kept.

## [4.5.3] - 2026-10-17

### Fixed

- **The MCP registry entry starts the server (#15).** `server.json` declared
  the package with no `packageArguments`, so a registry client that ran
  `uvx sdcvalidator` reached `main()` with no arguments, which printed the
  CLI help and exited; only `sdcvalidator-mcp serve --mcp` started a server.
  `server.json` now passes `mcp`, and the console script starts the stdio
  server with no arguments, with `mcp`, or with `serve --mcp` (kept for
  existing client configurations). `tests/test_registry_launch.py` starts
  the server each way and checks that `server.json` names the released
  version.

## [4.5.2] - 2026-09-16

### Fixed

- **The MCP server no longer exits on malformed input (VSL rollout R9).** A
  JSON value that was not an object, or `params` that was not one, raised
  `AttributeError` and ended the process. Every shape the protocol does not
  allow is answered with JSON-RPC `-32600` (`-32602` for tool `arguments`
  that are not an object) and the loop keeps reading.

### Added

- `SECURITY.md`: reporting, supported versions, and the MCP server's threat
  model.


## [4.5.1] - 2026-09-16

### Fixed

- **★ Instances that fill a type through `xsi:type` now validate.** Every
  input was normalised into a stdlib ElementTree, which resolves prefixes to
  Clark notation and discards the declarations. A prefixed QName appearing as
  content, which is what `xsi:type="sdc4:XdOrdinalType"` is, could then not be
  resolved and xmlschema raised `XMLSchemaKeyError` instead of validating. The
  SDC4 reference model declares `sdc4:XdOrdinal` and its siblings abstract, so
  every reference-model-valid instance that carries a workflow state failed.
  The prefix map is now read from a path or an `XMLResource` source and handed
  to xmlschema. A bare `ET.Element` has already lost its declarations; pass the
  path or an `XMLResource` for such instances.

### Changed

- **Package metadata corrected following a public footprint review (8 September 2026).**
  - PyPI author changed from "Semantic Data Charter Foundation" to **Axius SDC, Inc.**
    No such foundation exists as a legal entity, and a for-profit publishing under a
    Foundation byline reads as open-source-washing in procurement review.
  - `Development Status` classifier raised from `4 - Beta` to
    `5 - Production/Stable`, resolving a contradiction with the README, which
    said "Production-ready." Both statements were public.

  Neither change affects the API or behaviour. Both appear on PyPI at the next release.

## [4.5.0] - 2026-08-13

### Added

- **`sdcvalidator` console-script entry point** mapping to the MCP server
  (`sdcvalidator.mcp_server:main`), so `uvx sdcvalidator` launches the stdio MCP
  server directly. The existing `sdcvalidator-mcp` entry point is retained.
- **MCP registry publishing metadata.** Added a `server.json` (official MCP
  registry format, schema `2025-12-11`) and an `mcp-name` ownership marker in the
  README so the package can be published to the official MCP registry.

## [4.4.1]

### Changed
- `build_xsd11_schema(source, validation='strict', **kwargs)` now forwards extra
  keyword arguments (`uri_mapper`, `base_url`, `locations`, ...) to `XMLSchema11`,
  making it a true drop-in for the `XMLSchema11(...)` constructor. This lets
  consumers (SDCStudio, the VaaS resolver) that pass `uri_mapper`/`base_url`
  replace their direct `XMLSchema11(...)` builds with `build_xsd11_schema(...)`.

### Added
- `build_xsd11_schema` and `is_substitution_group_restriction_false_positive` are
  now exported from the package top level (`from sdcvalidator import ...`), not
  only from the `sdcvalidator.xsd11_restriction` submodule.

## [4.4.0]

### Added
- **XSD 1.1 substitution-group restriction support.** SDC4 data models restrict a
  content model that references an abstract substitution-group head (`sdc4:Item`)
  down to the specific member elements a model defines (for example a cluster's
  `label?, Item*` restricted to `label?, ms-A?, ms-B?`). This is valid under
  [XSD 1.1 Part 1 §3.4.6.4](https://www.w3.org/TR/xmlschema11-1/#derivation-ok-restriction),
  which replaced the removed XSD 1.0 particle name-matching rule (`NameAndTypeOK`),
  and is accepted by the Apache Xerces-J XML Schema 1.1 reference build. `xmlschema`
  still applies the removed rule and rejects the construct at build time; this
  release recognises that specific false positive so valid schemas build.
  - `build_xsd11_schema(source, validation='strict')` — builds strict as before,
    and only when a build fails solely on this false positive does it return a lax
    build. Any genuine error stays fatal; `lax`/`skip` pass through unchanged.
  - `is_substitution_group_restriction_false_positive(error)` — a structural
    (not message-only) recogniser: every element in the derived content model must
    either match a base element by name or be a member of a substitution group
    whose head is in the base content model, with compatible occurrences.
  - See `SDCRM/docs/VALIDATORS.md` for the specification citations and processor
    behaviour.

### Changed
- `SDC4Validator` and the `converters` helpers now build schemas through
  `build_xsd11_schema` instead of calling `XMLSchema11` directly.

### Note
- Strict validation is preserved for every case except this one valid construct:
  restricting to a non-member element, or widening occurrences, remains fatal, and
  a lax-built schema still enforces the restriction during instance validation
  (valid members accepted, non-members rejected). Behaviour matches the Xerces-J
  1.1 reference implementation.

## [4.3.0]

### Added
- **ExceptionalValue recovery** (the SDC4 "quarantine-and-tag" pattern). Semantic
  (Tier 2) validation errors on data-bearing elements are now recovered by
  inserting an ISO 21090 ExceptionalValue element instead of failing outright.
  This capability previously lived outside the open library; it is now part of
  FOSS `sdcvalidator` so every consumer and every generated application gets it.
  - `SDC4Validator.validate_with_recovery()` and `save_recovered_xml()`.
  - Module-level `validate_with_recovery(schema_path, xml_path, ...)` convenience function.
  - `ExceptionalValueType` and `EXCEPTIONAL_VALUE_TYPES` (the 16 ISO 21090 NULL Flavors).
  - `ErrorMapper` (maps a semantic error to an ExceptionalValue type) and
    `InstanceModifier` (inserts the EV element at the correct position).
  - `SDC4StructuralValidationError` raised on Tier 1 (structural) errors, which
    are never recovered.
  - `etree_tostring` re-exported from `xmlschema` for serializing recovered trees.
  - `SDC4Validator.iter_errors_with_mapping()`.

### Changed
- `SDC4Validator.validate_and_report()` now returns a **superset** report that
  keeps the existing `structural_errors`/`semantic_errors` breakdown and adds a
  flat `errors` list (with ExceptionalValue mapping) plus
  `exceptional_value_type_counts`. Existing keys are unchanged.
- `SDC4Validator.validate()`, `validate_structure()`, and `iter_errors()` now
  accept an `ElementTree.Element` or `xmlschema.XMLResource` in addition to a
  file path.
- Structural-vs-semantic tiering is now decided in one place: `ErrorMapper`
  delegates `is_structural_error()` to `ErrorClassifier`.

### Note
- This restores the `ExceptionalValueType` / `validate_with_recovery` /
  `etree_tostring` API that earlier consumers (including generated applications)
  import. The 4.1.0–4.2.1 line was structural-only; pin `>=4.3.0` to require the
  recovery capability.

"""Units of the examples: convertible and consistent with their quantity kinds.

Every unit (``qudt:Unit``) names its symbol, quantity kind, QUDT match and
its conversion to the SI unit; ``qudt:conversionMultiplier`` and
``qudt:conversionOffset`` are decimal numbers, typed ``xsd:decimal`` by the
context. Every quantity kind lists exactly the units that point to it.
"""

from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def documents() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(EXAMPLES.rglob("index.jsonld"))]


def nodes(kind: str) -> dict[str, dict]:
    return {n["@id"]: n for doc in documents() for n in doc["@graph"] if n.get("@type") == kind}


UNITS = nodes("qudt:Unit")
KINDS = nodes("qudt:QuantityKind")


def as_list(value) -> list:
    return value if isinstance(value, list) else [value]


def test_examples_have_units():
    if not UNITS:
        pytest.skip("no unit examples")
    assert KINDS


@pytest.mark.parametrize("iri", sorted(UNITS) or [None])
def test_unit_is_described_and_convertible(iri):
    if iri is None:
        pytest.skip("no unit examples")
    unit = UNITS[iri]
    assert unit.get("symbol"), iri
    assert unit.get("quantityKind"), iri
    assert unit.get("exactMatch") or unit.get("closeMatch"), f"{iri}: no QUDT match"
    for key in ("conversionMultiplier", "conversionOffset"):
        text = unit.get(key)
        assert isinstance(text, str), f"{iri}: {key} must be decimal text, got {text!r}"
        try:
            Decimal(text)
        except InvalidOperation:
            raise AssertionError(f"{iri}: {key} {text!r} is not a decimal number") from None
    assert Decimal(unit["conversionMultiplier"]) > 0, iri


def test_conversion_terms_are_typed_decimal():
    for doc in documents():
        if not any(n.get("@type") == "qudt:Unit" for n in doc["@graph"]):
            continue
        context = doc["@context"]
        for term, iri in (("conversionMultiplier", "qudt:conversionMultiplier"),
                          ("conversionOffset", "qudt:conversionOffset")):
            assert context[term] == {"@id": iri, "@type": "xsd:decimal"}


def test_units_and_quantity_kinds_agree():
    if not UNITS:
        pytest.skip("no unit examples")
    for iri, unit in UNITS.items():
        kind = unit["quantityKind"]
        assert kind in KINDS, f"{iri}: quantity kind {kind} is not described"
        assert iri in as_list(KINDS[kind].get("applicableUnit", [])), f"{kind} does not list {iri}"
    for kind, node in KINDS.items():
        for iri in as_list(node.get("applicableUnit", [])):
            assert iri in UNITS and UNITS[iri]["quantityKind"] == kind, f"{kind}: {iri}"

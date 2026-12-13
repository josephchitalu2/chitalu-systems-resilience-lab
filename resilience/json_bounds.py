"""Shared structural bounds for untrusted JSON documents.

The depth scanner is deliberately linear, iterative and operates on decoded
text before a recursive JSON parser sees the document. It does not fully
validate JSON grammar; ``json.loads`` remains responsible for that. It does
reject structurally unbalanced brackets (unmatched closers and mismatched
pairs) so that bracket scanning cannot silently disagree with the parser.
"""
from __future__ import annotations

MAX_JSON_DEPTH = 16

class JsonBoundsError(ValueError):
    """Decoded JSON text exceeds a structural safety bound."""

def nesting_depth(text: str) -> int:
    """Return the maximum ``[]``/``{}`` nesting depth outside JSON strings.

    Raise ``JsonBoundsError`` when a closing bracket has no matching opener or
    when the bracket types do not pair (for example ``[}``).
    """
    if not isinstance(text, str):
        raise TypeError("JSON depth scanning requires decoded text.")
    expected_closers = []
    maximum = 0
    in_string = False
    escaped = False
    for character in text:
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
        elif character == '"':
            in_string = True
        elif character == "[":
            expected_closers.append("]")
            if len(expected_closers) > maximum:
                maximum = len(expected_closers)
        elif character == "{":
            expected_closers.append("}")
            if len(expected_closers) > maximum:
                maximum = len(expected_closers)
        elif character in "]}":
            if not expected_closers:
                raise JsonBoundsError(
                    f"JSON document contains an unmatched closing bracket {character!r}."
                )
            expected = expected_closers.pop()
            if character != expected:
                raise JsonBoundsError(
                    "JSON document contains mismatched brackets: "
                    f"expected {expected!r} but found {character!r}."
                )
    return maximum

def check_depth(text: str, limit: int = MAX_JSON_DEPTH) -> None:
    """Raise ``JsonBoundsError`` when nesting exceeds the allowed depth."""
    depth = nesting_depth(text)
    if depth > limit:
        raise JsonBoundsError(
            f"JSON document nesting depth {depth} exceeds the maximum of {limit}."
        )

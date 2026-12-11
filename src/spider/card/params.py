"""Agent-input validation against an action's `params`, plus the JSON Schema for MCP."""

from __future__ import annotations

import re
from typing import Any

from spider.card.model import Action, Param

CONFIRMATION_ARG = "_confirmation_id"


INTEGER = re.compile(r"-?\d+")
NUMBER = re.compile(r"-?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?")
BOOLEANS = {"true": True, "false": False}


def _from_text(spec: Param, value: Any) -> Any:
    """A value given as its exact text form, as the typed value: "2" for an integer, "1.5" for a number,
    "true" for a boolean; and a number given for a text param, as its text. Agents often send numbers as
    strings and strings as numbers, and a mapper's examples are the text it typed. Anything else is returned
    as it is (and then fails the type check)."""
    if spec.type == "string" and isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)  # a page number or an id sent as a number, for a text param
    if not isinstance(value, str):
        return value
    text = value.strip()
    if spec.type == "integer" and INTEGER.fullmatch(text):
        return int(text)
    if spec.type == "number" and NUMBER.fullmatch(text):
        return int(text) if INTEGER.fullmatch(text) else float(text)
    if spec.type == "boolean" and text.lower() in BOOLEANS:
        return BOOLEANS[text.lower()]
    if spec.type == "enum" and value not in (spec.values or []):
        # "latest" for the option "🆕 Latest": the same letters and digits, case and icons aside
        same = [v for v in spec.values or [] if isinstance(v, str) and _words(v) == _words(text)]
        if len(same) == 1:
            return same[0]
    return value


def _words(text: str) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", text).split()).casefold()


def _type_error(spec: Param, value: Any) -> str | None:
    t = spec.type
    if t == "string":
        ok = isinstance(value, str)
    elif t == "integer":
        ok = isinstance(value, int) and not isinstance(value, bool)
    elif t == "number":
        ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    elif t == "boolean":
        ok = isinstance(value, bool)
    else:  # enum
        if value not in (spec.values or []):
            return f"must be one of {spec.values}"
        return None
    return None if ok else f"must be {'an' if t == 'integer' else 'a'} {t}"


def coerce_params(specs: dict[str, Param], given: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Validate `given` and apply defaults.

    Returns (params, field_errors). `params` excludes `_`-prefixed keys and
    optional params with no value and no default.
    """
    errors: dict[str, str] = {}
    out: dict[str, Any] = {}
    for key in given:
        if key.startswith("_"):
            if key != CONFIRMATION_ARG:
                errors[key] = "reserved name"
        elif key not in specs:
            errors[key] = "unknown param"
    for name, spec in specs.items():
        value = given.get(name)
        if value is None:
            if spec.required:
                errors[name] = "required"
            elif spec.has_default:
                out[name] = spec.default
            continue
        value = _from_text(spec, value)
        err = _type_error(spec, value)
        if err:
            errors[name] = err
        else:
            out[name] = value
    return out, errors


def format_field_errors(errors: dict[str, str]) -> str:
    return "; ".join(f"{k}: {v}" for k, v in sorted(errors.items()))


SPEND_PREFIX = "This will spend money. "


def tool_description(action: Action) -> str:
    """The MCP tool description: the card's description, plus confirmation instructions when needed."""
    text = action.description
    if action.spends:
        text += " This action spends money."
    if action.requires_confirmation:
        text += (
            " Requires the user's confirmation: the first call sends nothing and returns NEEDS_CONFIRMATION "
            "with a summary. Show that summary to the user and wait for their explicit approval before "
            "calling again with _confirmation_id. Their original request is not approval."
        )
    return text


def confirmation_summary(action: Action, canonical: str) -> str:
    """The summary shown to the user (spec: the action description plus the params)."""
    prefix = SPEND_PREFIX if action.spends else ""
    return f"{prefix}{action.description} Params: {canonical}"


_JSON_TYPES = {"string": "string", "integer": "integer", "number": "number", "boolean": "boolean"}


def input_schema(specs: dict[str, Param], requires_confirmation: bool) -> dict[str, Any]:
    """JSON Schema for the MCP tool's input."""
    props: dict[str, Any] = {}
    for name, spec in specs.items():
        prop: dict[str, Any] = {}
        if spec.type == "enum":
            prop["enum"] = list(spec.values or [])
        else:
            prop["type"] = _JSON_TYPES[spec.type]
        if spec.description:
            prop["description"] = spec.description
        if spec.has_default:
            prop["default"] = spec.default
        if spec.example is not None:
            prop["examples"] = [spec.example]
        props[name] = prop
    if requires_confirmation:
        props[CONFIRMATION_ARG] = {
            "type": "string",
            "description": "Confirmation id from a previous NEEDS_CONFIRMATION result. Only pass it after "
            "the user has seen that result's summary and explicitly approved it; then call again with "
            "identical params plus this id. Never pass it on your own judgement.",
        }
    schema: dict[str, Any] = {"type": "object", "properties": props, "additionalProperties": False}
    required = [n for n, s in specs.items() if s.required]
    if required:
        schema["required"] = required
    return schema

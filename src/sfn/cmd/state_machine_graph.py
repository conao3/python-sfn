import argparse
import functools
import html
import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..util.asset.aws_icon import aws_icon

INTEGRATION_ARN = re.compile(
    r"arn:[^:]+:states:::(?:aws-sdk:)?(?P<service>[^:]+):(?P<action>[^:]+)"
)

# Graphviz reinterprets backslashes in quoted IDs and copies IDs into SVG
# titles and comments, where it leaves XML references and noncharacters as is.
UNSAFE_ID = re.compile(r"[\\\x00-\x1f\x7f\ud800-\udfff\ufffe\uffff]|&#?[0-9A-Za-z]*;")


def _label_text(value: str) -> str:
    """Escape text for a Graphviz HTML-like label, which must be valid XML."""
    text = html.escape(
        re.sub(
            r"[\x00-\x08\x0b-\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", "\ufffd", value
        ),
        quote=False,
    )
    # Graphviz expands sequences such as \N and \G even in HTML-like labels.
    return text.replace("\\", r"\\")


def graph_dot(definition: Any) -> str:
    if not isinstance(definition, dict):
        raise TypeError("the state machine definition must be a JSON object")
    states = definition.get("States")
    if not isinstance(states, dict):
        raise TypeError("States must be a JSON object")
    if any(not isinstance(name, str) or not name for name in states):
        raise ValueError("state names must be non-empty strings")

    # DOT quoted IDs allow ordinary ASL names, including spaces, Unicode,
    # quotes, and DOT keywords. Use aliases for names that are unsafe as IDs.
    used_ids = set(states)

    def free_id(name: str) -> str:
        while name in used_ids:
            name = "_" + name
        used_ids.add(name)
        return json.dumps(name, ensure_ascii=False)

    start = free_id("START")
    end = free_id("END")
    ids = {
        name: (
            free_id(f"_state_{index}")
            if UNSAFE_ID.search(name)
            else json.dumps(name, ensure_ascii=False)
        )
        for index, name in enumerate(states)
    }

    def target(name: Any, location: str) -> str:
        if not isinstance(name, str) or name not in ids:
            raise ValueError(f"{location} must name an existing state")
        return ids[name]

    lines = [
        "digraph {",
        'node [shape=box, margin="0.3,0"];',
        'node [fontname="Helvetica,Arial,sans-serif"];',
        'edge [fontname="Helvetica,Arial,sans-serif"];',
        f'{start} [label="START", shape=ellipse];',
        f'{end} [label="END", shape=doublecircle, margin=0.05];',
        f"{start} -> {target(definition.get('StartAt'), 'StartAt')};",
    ]
    find_icon = functools.cache(aws_icon)
    for name, state in states.items():
        lines.extend(_state_dot(name, state, ids[name], end, target, find_icon))

    lines.append("}")
    return "\n".join(lines)


def _state_dot(
    name: str,
    state: Any,
    node: str,
    end: str,
    target: Callable[[Any, str], str],
    find_icon: Callable[[str], str | None],
) -> list[str]:
    location = f"state {name!r}"
    if not isinstance(state, dict):
        raise TypeError(f"{location} must be a JSON object")
    kind = state.get("Type")
    if not isinstance(kind, str) or not kind:
        raise ValueError(f"{location} Type must be a non-empty string")
    label = kind
    resource = state.get("Resource")
    icon = None
    if resource is not None:
        if not isinstance(resource, str):
            raise ValueError(f"{location} Resource must be a string")
        if match := INTEGRATION_ARN.match(resource):
            service, action = match.group("service", "action")
            label = f"{service}.{action}"
            icon = find_icon(service)

    lines = []
    lines.append(
        f'{node} [label=<<FONT POINT-SIZE="10" COLOR="gray40">'
        f"{_label_text(label)}</FONT><BR />{_label_text(name)}>];"
    )
    if icon:
        lines.append(
            f'{node} [image={json.dumps(icon, ensure_ascii=False)}, imagepos="tl"];'
        )

    def edge(value: Any, field: str, style: str = "") -> None:
        suffix = f' [style="{style}"]' if style else ""
        lines.append(f"{node} -> {target(value, f'{location} {field}')}{suffix};")

    def branches(field: str, style: str = "") -> None:
        rules = state.get(field)
        if not isinstance(rules, list):
            raise TypeError(f"{location} {field} must be an array")
        for index, rule in enumerate(rules, start=1):
            if not isinstance(rule, dict):
                raise TypeError(f"{location} {field}[{index}] must be a JSON object")
            edge(rule.get("Next"), f"{field}[{index}].Next", style)

    if kind == "Choice":
        branches("Choices")
        if "Default" in state:
            edge(state["Default"], "Default", "bold")
    if "End" in state and not isinstance(state["End"], bool):
        raise ValueError(f"{location} End must be a boolean")
    if kind == "Succeed" or state.get("End"):
        lines.append(f"{node} -> {end};")
    if "Next" in state:
        edge(state["Next"], "Next")
    if "Catch" in state:
        branches("Catch", "dashed")

    return lines


def main(args: argparse.Namespace):
    source = getattr(args, "definition", "-")
    try:
        raw = (
            sys.stdin.read()
            if source == "-"
            else Path(source).read_text(encoding="utf-8")
        )
        definition = json.loads(raw)
        graph = graph_dot(definition)
    except json.JSONDecodeError as exc:
        raise SystemExit(
            f"state-machine-graph: invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from None
    except (OSError, TypeError, ValueError) as exc:
        raise SystemExit(f"state-machine-graph: {exc}") from None
    print(graph)


def add_subparser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser("state-machine-graph")
    parser.add_argument(
        "definition",
        nargs="?",
        default="-",
        metavar="FILE",
        help="read the ASL JSON from FILE (default: standard input)",
    )
    parser.set_defaults(handler=main)

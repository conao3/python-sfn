import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from sfn.cmd.state_machine_graph import graph_dot

DEFINITION = {
    "StartAt": "START",
    "States": {
        "START": {
            "Type": "Choice",
            "Choices": [
                {"Variable": "$.complete", "BooleanEquals": True, "Next": "END"}
            ],
            "Default": '仕分け & "review"',
        },
        '仕分け & "review"': {
            "Type": "Task",
            "Resource": "arn:aws-cn:states:::aws-sdk:dynamodb:getItem",
            "Next": "END",
            "Catch": [{"ErrorEquals": ["States.ALL"], "Next": "Needs <review>"}],
        },
        "END": {"Type": "Succeed"},
        "Needs <review>": {"Type": "Fail"},
    },
}

SIMPLE_DEFINITION = {
    "StartAt": "Only state",
    "States": {"Only state": {"Type": "Pass", "End": True}},
}


class GraphTests(unittest.TestCase):
    def test_choice_default_catch_and_synthetic_boundary_collisions(self):
        with patch("sfn.cmd.state_machine_graph.aws_icon", return_value=None) as icon:
            dot = graph_dot(DEFINITION)
        icon.assert_called_once_with("dynamodb")
        self.assertIn('"_START" -> "START";', dot)
        self.assertIn('"START" -> "END";', dot)
        self.assertIn(r'"START" -> "仕分け & \"review\"" [style="bold"];', dot)
        self.assertIn(
            r'"仕分け & \"review\"" -> "Needs <review>" [style="dashed"];', dot
        )
        self.assertIn('"END" -> "_END";', dot)
        self.assertIn("dynamodb.getItem", dot)
        self.assertIn('仕分け &amp; "review"', dot)
        self.assertIn("Needs &lt;review&gt;", dot)

    def test_names_with_a_backslash_have_distinct_node_ids(self):
        definition = {
            "StartAt": r"Line\n",
            "States": {
                r"Line\n": {"Type": "Pass", "Next": "Line\n"},
                "Line\n": {"Type": "Succeed"},
                "_state_0": {"Type": "Fail"},
            },
        }
        dot = graph_dot(definition)
        self.assertIn('"START" -> "__state_0";', dot)
        self.assertIn('"__state_0" -> "_state_1";', dot)
        self.assertIn('"_state_1" -> "END";', dot)

    def test_missing_or_mistyped_fields_explain_the_problem(self):
        for definition, error in [
            ([], "definition must be a JSON object"),
            ({"States": []}, "States must be a JSON object"),
            ({"States": {}, "StartAt": []}, "StartAt must name an existing state"),
            ({"States": {"A": []}, "StartAt": "A"}, "state 'A' must be a JSON object"),
            ({"States": {"A": {}}, "StartAt": "A"}, "state 'A' Type must be"),
            (
                {"States": {"A": {"Type": "Pass", "Next": "B"}}, "StartAt": "A"},
                "state 'A' Next must name an existing state",
            ),
            (
                {"States": {"A": {"Type": "Choice", "Choices": [{}]}}, "StartAt": "A"},
                r"state 'A' Choices\[1\]\.Next must name an existing state",
            ),
            (
                {"States": {"A": {"Type": "Task", "Catch": {}}}, "StartAt": "A"},
                "state 'A' Catch must be an array",
            ),
        ]:
            with (
                self.subTest(definition=definition),
                self.assertRaisesRegex((TypeError, ValueError), error),
            ):
                graph_dot(definition)

    @unittest.skipUnless(shutil.which("dot"), "Graphviz is not installed")
    def test_graphviz_renders_graph(self):
        with patch("sfn.cmd.state_machine_graph.aws_icon", return_value=None):
            dot = graph_dot(DEFINITION)
        result = subprocess.run(
            ["dot", "-Tsvg"], input=dot, capture_output=True, text=True, check=False
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertIn("dynamodb.getItem", result.stdout)
        self.assertIn("Needs &lt;review&gt;", result.stdout)
        self.assertIn("仕分け &amp;", result.stdout)

    def test_names_unsafe_in_svg_identifiers_use_aliases(self):
        for name in ("&;", "a&b;", "&#0;", "&#x1;", "a\ufffe", "a\uffff"):
            with self.subTest(name=name):
                dot = graph_dot(
                    {"StartAt": name, "States": {name: {"Type": "Succeed"}}}
                )
                self.assertIn('"START" -> "_state_0";', dot)
                self.assertIn('"_state_0" -> "END";', dot)

    @unittest.skipUnless(shutil.which("dot"), "Graphviz is not installed")
    def test_graphviz_svg_is_well_formed_for_special_names(self):
        for name in ("R&D", "&;", "a&b;", "&#0;", "&#x1;", "a\ufffe", "a\uffff"):
            with self.subTest(name=name):
                result = subprocess.run(
                    ["dot", "-Tsvg"],
                    input=graph_dot(
                        {"StartAt": name, "States": {name: {"Type": "Succeed"}}}
                    ),
                    capture_output=True,
                    encoding="utf-8",
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                labels = {
                    element.text
                    for element in ET.fromstring(result.stdout).iter(
                        "{http://www.w3.org/2000/svg}text"
                    )
                }
                self.assertIn(re.sub("[\ufffe\uffff]", "\ufffd", name), labels)


class GraphCommandTests(unittest.TestCase):
    def run_cli(self, *args, input_text="", cwd=None):
        env = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith("AWS_")
        }
        env["AWS_EC2_METADATA_DISABLED"] = "true"
        env["AWS_CONFIG_FILE"] = os.devnull
        env["AWS_SHARED_CREDENTIALS_FILE"] = os.devnull
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
        return subprocess.run(
            [sys.executable, "-S", "-m", "sfn", *args],
            cwd=cwd,
            input=input_text,
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )

    def test_module_cli_file_input_matches_stdin(self):
        payload = json.dumps(SIMPLE_DEFINITION)
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "sample.asl.json").write_text(payload, encoding="utf-8")
            file_result = self.run_cli(
                "state-machine-graph", "sample.asl.json", cwd=tmp
            )
            stdin_result = self.run_cli(
                "state-machine-graph", input_text=payload, cwd=tmp
            )
            dash_result = self.run_cli(
                "state-machine-graph", "-", input_text=payload, cwd=tmp
            )
        for result in (file_result, stdin_result, dash_result):
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            self.assertEqual(result.stdout, graph_dot(SIMPLE_DEFINITION) + "\n")

    def test_invalid_input_has_no_partial_dot_or_traceback(self):
        for payload, error in [
            ("{", "invalid JSON at line 1, column 2"),
            (
                '{"States": {}, "StartAt": "missing"}',
                "StartAt must name an existing state",
            ),
        ]:
            with self.subTest(payload=payload):
                result = self.run_cli("state-machine-graph", input_text=payload)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn(error, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_missing_file_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_cli("state-machine-graph", "missing.json", cwd=tmp)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("missing.json", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

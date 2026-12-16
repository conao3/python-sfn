import csv
import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, patch

from sfn.__main__ import main

ARN = "arn:aws:states:us-east-1:123456789012:stateMachine:Example"


class AwsCommandTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.sdk = Mock()
        self.sdk.client.return_value = self.client
        self.paginator = self.client.get_paginator.return_value
        sdk_patch = patch.dict(sys.modules, {"boto3": self.sdk})
        sdk_patch.start()
        self.addCleanup(sdk_patch.stop)

    def run_cli(self, *args):
        stdout = io.StringIO()
        with patch.object(sys, "argv", ["sfn", *args]), redirect_stdout(stdout):
            main()
        return stdout.getvalue()

    def test_describe_serializes_timestamps(self):
        self.client.describe_state_machine.return_value = {
            "stateMachineArn": ARN,
            "definition": "{}",
            "creationDate": datetime(2026, 1, 2, tzinfo=UTC),
        }
        output = json.loads(
            self.run_cli("describe-state-machine", "--state-machine-arn", ARN)
        )
        self.sdk.client.assert_called_once_with("stepfunctions")
        self.client.describe_state_machine.assert_called_once_with(stateMachineArn=ARN)
        self.assertEqual(output["definition"], "{}")
        self.assertEqual(output["creationDate"], "2026-01-02 00:00:00+00:00")

    def test_state_machine_list_keeps_order_across_pages(self):
        self.paginator.paginate.return_value = [
            {"stateMachines": [{"stateMachineArn": ARN}]},
            {"stateMachines": [{"stateMachineArn": ARN + "Two"}]},
        ]
        output = self.run_cli("list-state-machines", "--max-items", "2")
        self.sdk.client.assert_called_once_with("stepfunctions")
        self.client.get_paginator.assert_called_once_with("list_state_machines")
        self.paginator.paginate.assert_called_once_with(
            PaginationConfig={"MaxItems": 2}
        )
        self.assertEqual(output.splitlines(), [ARN, ARN + "Two"])

    def test_execution_csv_writes_header_even_without_executions(self):
        for pages in ([{"executions": []}], []):
            with self.subTest(pages=pages):
                self.paginator.paginate.return_value = pages
                output = self.run_cli("list-executions", "--state-machine-arn", ARN)
                self.assertEqual(
                    list(csv.reader(io.StringIO(output))),
                    [["name", "status", "start_date", "stop_date", "duration"]],
                )
                self.paginator.paginate.assert_called_with(
                    stateMachineArn=ARN, PaginationConfig={"MaxItems": 100}
                )

    def test_execution_csv_preserves_quoting_and_missing_stop_time(self):
        started = datetime(2026, 1, 2, 3, 4, 5, 123456, tzinfo=UTC)
        self.paginator.paginate.return_value = iter(
            [
                {"executions": []},
                {
                    "executions": [
                        {
                            "name": "finished, job",
                            "status": "SUCCEEDED",
                            "startDate": started,
                            "stopDate": started
                            + timedelta(seconds=2, milliseconds=340),
                        }
                    ]
                },
                {
                    "executions": [
                        {
                            "name": "active",
                            "status": "RUNNING",
                            "startDate": started,
                        }
                    ]
                },
            ]
        )
        output = self.run_cli("list-executions", "--state-machine-arn", ARN)
        rows = list(csv.DictReader(io.StringIO(output)))
        self.assertEqual(
            rows[0],
            {
                "name": "finished, job",
                "status": "SUCCEEDED",
                "start_date": "2026-01-02T03:04:05+00:00",
                "stop_date": "2026-01-02T03:04:07+00:00",
                "duration": "0:00:02",
            },
        )
        self.assertEqual(rows[1]["name"], "active")
        self.assertEqual(rows[1]["stop_date"], "")
        self.assertEqual(rows[1]["duration"], "")

    def test_execution_status_filter_is_passed_to_paginator(self):
        self.paginator.paginate.return_value = [{"executions": []}]
        self.run_cli(
            "list-executions",
            "--state-machine-arn",
            ARN,
            "--max-items",
            "20",
            "--status",
            "FAILED",
        )
        self.sdk.client.assert_called_once_with("stepfunctions")
        self.client.get_paginator.assert_called_once_with("list_executions")
        self.paginator.paginate.assert_called_once_with(
            stateMachineArn=ARN,
            statusFilter="FAILED",
            PaginationConfig={"MaxItems": 20},
        )

    def test_zero_items_does_not_create_a_client(self):
        self.assertEqual(self.run_cli("list-state-machines", "--max-items", "0"), "")
        self.assertEqual(
            self.run_cli(
                "list-executions", "--state-machine-arn", ARN, "--max-items", "0"
            ).strip(),
            "name,status,start_date,stop_date,duration",
        )
        self.sdk.client.assert_not_called()

    def test_invalid_args_stop_before_creating_an_aws_client(self):
        for args in [
            ["list-state-machines", "--max-items", "-1"],
            ["list-state-machines", "--max-items", "lots"],
            ["list-executions", "--state-machine-arn", ARN, "--status", "INVALID"],
        ]:
            with self.subTest(args=args):
                with (
                    redirect_stderr(io.StringIO()),
                    self.assertRaises(SystemExit) as raised,
                ):
                    self.run_cli(*args)
                self.assertEqual(raised.exception.code, 2)
        self.sdk.client.assert_not_called()

    def test_first_page_error_does_not_emit_empty_csv(self):
        def failing_pages():
            yield from ()
            raise RuntimeError("synthetic paginator failure")

        self.paginator.paginate.return_value = failing_pages()
        stdout = io.StringIO()
        with (
            patch.object(
                sys, "argv", ["sfn", "list-executions", "--state-machine-arn", ARN]
            ),
            redirect_stdout(stdout),
            self.assertRaisesRegex(RuntimeError, "synthetic paginator failure"),
        ):
            main()
        self.assertEqual(stdout.getvalue(), "")

import argparse
import csv
import sys
from datetime import timedelta
from itertools import chain

from ._aws import nonnegative_int, stepfunctions_client

FIELDS = ("name", "status", "start_date", "stop_date", "duration")
STATUSES = ("RUNNING", "SUCCEEDED", "FAILED", "TIMED_OUT", "ABORTED")


def main(args: argparse.Namespace):
    writer = csv.writer(sys.stdout)
    if args.max_items == 0:
        writer.writerow(FIELDS)
        return

    sfn_client = stepfunctions_client()
    paginator = sfn_client.get_paginator("list_executions")
    filters = {}
    if status := getattr(args, "status", None):
        filters["statusFilter"] = status
    pages = iter(
        paginator.paginate(
            stateMachineArn=args.state_machine_arn,
            PaginationConfig={"MaxItems": args.max_items},
            **filters,
        )
    )

    # Load the first page before writing a CSV header so an AWS error before
    # any results does not yield an apparently successful, empty CSV.
    first_page = next(pages, {"executions": []})
    writer.writerow(FIELDS)
    for page in chain((first_page,), pages):
        for execution in page["executions"]:
            started = execution["startDate"]
            stopped = execution.get("stopDate")
            duration = ""
            if stopped is not None:
                elapsed = stopped - started
                duration = str(elapsed - timedelta(microseconds=elapsed.microseconds))
            writer.writerow(
                (
                    execution["name"],
                    execution["status"],
                    started.isoformat(timespec="seconds"),
                    stopped.isoformat(timespec="seconds")
                    if stopped is not None
                    else "",
                    duration,
                )
            )


def add_subparser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser("list-executions")
    parser.add_argument("--state-machine-arn", required=True)
    parser.add_argument("--max-items", type=nonnegative_int, default=100)
    parser.add_argument(
        "--status", choices=STATUSES, help="filter executions by status"
    )
    parser.set_defaults(handler=main)

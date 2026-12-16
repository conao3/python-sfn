import argparse

from ._aws import nonnegative_int, stepfunctions_client


def main(args: argparse.Namespace):
    if args.max_items == 0:
        return
    sfn_client = stepfunctions_client()
    paginator = sfn_client.get_paginator("list_state_machines")
    for page in paginator.paginate(PaginationConfig={"MaxItems": args.max_items}):
        for state_machine in page["stateMachines"]:
            print(state_machine["stateMachineArn"])


def add_subparser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser("list-state-machines")
    parser.add_argument("--max-items", type=nonnegative_int, default=100)
    parser.set_defaults(handler=main)

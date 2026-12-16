import argparse
import json

from ._aws import stepfunctions_client


def main(args: argparse.Namespace):
    sfn_client = stepfunctions_client()
    res = sfn_client.describe_state_machine(stateMachineArn=args.state_machine_arn)
    print(json.dumps(res, default=str, indent=2))


def add_subparser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser("describe-state-machine")
    parser.add_argument("--state-machine-arn", required=True)
    parser.set_defaults(handler=main)

<p align="center"><img src="docs/assets/banner.png" alt="sfn: A command-line tool to list, describe and draw AWS Step Functions state machines" width="880"></p>
<p align="center"><strong>A command-line tool to list, describe and draw AWS Step Functions state machines</strong></p>
<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-sfn" alt="License"></a> <a href="https://github.com/conao3/python-sfn/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-sfn?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#commands">Commands</a> | <a href="#license">License</a></p>

Inspecting AWS Step Functions executions and visualizing Amazon States Language (ASL) definitions usually means clicking through the AWS Console or chaining verbose `aws stepfunctions` commands with `jq`. `sfn` is a command-line tool that lists state machines, exports executions as CSV, describes definitions, and renders local ASL JSON files as Graphviz DOT graphs offline.

## Installation

Install from PyPI:

```bash
pip install sfn
```

## Usage

List state machines and export failed executions as CSV:

```bash
sfn list-state-machines
sfn list-executions --state-machine-arn arn:aws:states:us-east-1:123456789012:stateMachine:order-flow --status FAILED
```

Render a local ASL JSON definition to a Graphviz DOT graph without calling AWS:

```bash
sfn state-machine-graph workflow.asl.json | dot -Tpng -o workflow.png
```

Example DOT output:

```dot
digraph G {
  "ValidateOrder" -> "ChargePayment";
  "ChargePayment" -> "SendReceipt";
}
```

## Commands

| Command | Description |
| --- | --- |
| `list-state-machines` | List Step Functions state machines in your AWS account. |
| `list-executions` | Output executions in CSV format with optional `--status` filtering. |
| `describe-state-machine` | Fetch metadata and the ASL definition for a state machine. |
| `state-machine-graph` | Generate Graphviz DOT graphs offline from a local ASL JSON file. |

## License

Licensed under the [Apache License 2.0](LICENSE). Copyright (c) conao3.

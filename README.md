<p align="center"><img src="docs/assets/banner.png" alt="sfn: A command-line tool to list, describe and draw AWS Step Functions state machines" width="880"></p>
<p align="center"><strong>A command-line tool to list, describe and draw AWS Step Functions state machines</strong></p>
<p align="center"><a href="https://github.com/conao3/python-sfn/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-sfn?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Install</a> | <a href="#usage">Usage</a> | <a href="#license">License</a></p>
<h1>sfn</h1>

A command-line tool for working with AWS Step Functions. Provides streamlined commands for listing, describing, and visualizing state machines and their executions.

## Features

- **List state machines** - Quickly enumerate all state machines in your AWS account
- **List executions** - View execution history with status, timing, and duration in CSV format
- **Describe state machines** - Get detailed JSON output of state machine configurations
- **Generate graphs** - Create Graphviz DOT diagrams from state machine definitions for visualization

## Requirements

- Python 3.11 or higher
- AWS credentials configured (via environment variables, AWS CLI, or IAM role) for listing and describing resources
- Graphviz is optional and only needed to render DOT into images

## Installation

```bash
pip install sfn
```

Or install from source using Poetry:

```bash
git clone https://github.com/conao3/python-sfn.git
cd python-sfn
poetry install
```

## Usage

### List State Machines

```bash
sfn list-state-machines
sfn list-state-machines --max-items 50
```

Listing commands return up to 100 items by default. Use `--max-items 0` for an empty result without contacting AWS.

### List Executions

```bash
sfn list-executions --state-machine-arn arn:aws:states:us-east-1:123456789012:stateMachine:MyStateMachine
```

Outputs CSV with columns `name,status,start_date,stop_date,duration`. An empty result still includes the header. Running executions have blank stop dates and durations.

Add `--status FAILED` to show only failed executions. The accepted values are `RUNNING`, `SUCCEEDED`, `FAILED`, `TIMED_OUT`, and `ABORTED`.

### Describe State Machine

```bash
sfn describe-state-machine --state-machine-arn arn:aws:states:us-east-1:123456789012:stateMachine:MyStateMachine
```

### Generate State Machine Graph

Read a local Amazon States Language JSON definition or pipe one to the command. Graph generation does not use AWS.

```bash
sfn state-machine-graph workflow.asl.json > graph.dot
sfn state-machine-graph < workflow.asl.json > graph.dot
dot -Tpng graph.dot -o graph.png
```

Use `-` to explicitly read standard input. To graph a deployed workflow, first extract the definition from the describe response:

```bash
sfn describe-state-machine --state-machine-arn "$STATE_MACHINE_ARN" \
  | jq '.definition | fromjson' | sfn state-machine-graph > graph.dot
```

The graph shows top-level transitions, including choice, default, and catch paths. It can reference matching AWS service icons when run from a source checkout.

## Development

Run the test suite without AWS credentials or network access:

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

If Graphviz is available on your PATH, the suite also checks that a generated graph renders to SVG.

## License

Apache-2.0

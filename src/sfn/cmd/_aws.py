import argparse


def stepfunctions_client():
    """Load the AWS SDK only for commands that call Step Functions."""
    import boto3

    return boto3.client("stepfunctions")


def nonnegative_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a non-negative integer") from None
    if number < 0:
        raise argparse.ArgumentTypeError("must be a non-negative integer")
    return number

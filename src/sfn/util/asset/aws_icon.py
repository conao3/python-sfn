import functools
import glob
import os
from collections.abc import Callable


@functools.cache
def _icons_in(directory: str) -> list[str]:
    return glob.glob("asset/aws/*.svg", root_dir=directory)


def get_icons() -> list[str]:
    try:
        directory = os.getcwd()
    except FileNotFoundError:  # the working directory was deleted
        return []
    return _icons_in(directory)


get_icons.cache_info = _icons_in.cache_info
get_icons.cache_clear = _icons_in.cache_clear
get_icons.cache_parameters = _icons_in.cache_parameters


def aws_icon(name: str) -> str | None:
    icons = get_icons()
    if not icons:
        return None

    import pydantic.alias_generators

    mappings = {
        "dynamodb": "DynamoDB",
        "states": "Step-Functions",
    }

    name = mappings.get(name, name)

    fns: list[Callable[[str], str]] = [
        lambda name: name,
        lambda name: pydantic.alias_generators.to_pascal(name),
    ]

    for fn in fns:
        elm = fn(name)
        if (res := f"asset/aws/Arch_{elm}_16.svg") in icons:
            return res

        if (res := f"asset/aws/Arch_Amazon-{elm}_16.svg") in icons:
            return res

        if (res := f"asset/aws/Arch_AWS-{elm}_16.svg") in icons:
            return res

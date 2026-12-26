# Stage 1 audit

All 11 source modules and both test files at the baseline revision. Stage 1 only. Findings require independent verification before edits.

## S1  Graphviz expands literal backslashes in labels

bug in `src/sfn/cmd/state_machine_graph.py:21-28,105`

On dot 2.42.4, a single Succeed state named foo\N renders as foo_state_0. The alias protects the ID, but XML escaping still leaves Graphviz substitutions active in the label.

Render graph_dot with StartAt and the only state key both equal to Python r'foo\N'. Parse dot -Tsvg and compare the SVG text to the input. The backslash ID test checks edges only.

## S2  Icon inventory survives a working directory change

bug in `src/sfn/util/asset/aws_icon.py:6-14`

get_icons caches a relative glob without a directory key. A long-lived caller can emit a nonexistent image path or miss available icons. Single-directory CLI runs are unaffected.

With Pydantic installed, call aws_icon('lambda') in the checkout, change to an empty directory and call again. Both return asset/aws/Arch_AWS-Lambda_16.svg although the second path is absent.

## S3  Lambda forwards its sole argument unchanged

redundant wrapper in `src/sfn/util/asset/aws_icon.py:25-28`

The second callable only invokes pydantic.alias_generators.to_pascal(name). The first callable preserves the raw spelling and has a separate purpose.

Compare the forwarding lambda with a direct callable reference for mapped names, ordinary hits and misses. Preserve lazy conversion on a raw hit.

## S4  Three path probes differ only by prefix

duplicated logic in `src/sfn/util/asset/aws_icon.py:32-39`

Each block formats the same suffix, tests list membership and returns the first hit.

Check a prefix loop against fixtures with multiple matches. Preserve empty, Amazon-, AWS- priority within each spelling.

## No findings

No tests that cannot fail, comments repeating code, dead legacy paths or fixed sleeps. The paginator generator delays failure until iteration. Graph subprocess cases cover distinct input modes and errors. Comments explain first-page ordering and DOT escaping. No victim-process sleeps occur.

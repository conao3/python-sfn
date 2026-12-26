# Independent disproof at 2a9652e804504041ce97aa666626b06d32385c72

## Audit findings

Survived: 2 / Disproved: 2 / Vetoed: 0

### S1 (survived) Graphviz changes literal state names

`src/sfn/cmd/state_machine_graph.py:21-28,105`

I passed a single Succeed state through graph_dot and dot -Tsvg, then parsed the SVG text elements. On Graphviz 2.42.4, `foo\N` became `foo_state_0` and `foo\G` became `foo%3`. The control `R&D` round-tripped. Aliasing protects edge IDs but leaves substitutions active in HTML-like labels. tests/test_graph.py checks backslash edges and renders other special names. Include literal backslashes in the rendered text checks and preserve ID allocation and XML escaping.

### S2 (survived) The first working directory controls later graphs

`src/sfn/util/asset/aws_icon.py:6-14`

After clearing get_icons once, I rendered a Lambda task in the checkout and then in tests/ in one process. Both graphs referenced asset/aws/Arch_AWS-Lambda_16.svg, absent in tests/. Clearing once and reversing the order left both graphs without an image despite 305 SVGs in the checkout. The zero-argument cache retains relative glob results. Separate CLI processes and the mocked resolver in tests/test_graph.py hide this defect. Keep get_icons() returning a list, its cache controls, relative paths and the early return before importing Pydantic when no icons exist.

### S3 (disproved) The forwarding lambda is a style issue

`src/sfn/util/asset/aws_icon.py:25-28`

The second callable runs after raw misses, including lambda. A direct to_pascal reference can preserve lazy conversion but removes no dead branch. The mapped states and dynamodb names hit without conversion. No independent correctness benefit or qualifying speedup justifies this isolated change.

### S4 (disproved) Prefix order selects the winning icon

`src/sfn/util/asset/aws_icon.py:30-39`

I checked all 64 subsets of six candidate paths for each of states, dynamodb, lambda, sns and foo with an unrelated SVG present. All 320 results agreed with raw then Pascal spelling, each trying bare, Amazon-, AWS- in order. A conversion spy confirmed raw hits skipped conversion. Each probe can win. A loop would retain the same searches and has no demonstrated gain.

## Supplemental leads counted separately

### 10wh (survived) Repeated service lookups

I reran the 6,000-task fixture in 10wh.md with 12 alternating AB/BA pairs per service, warm inventory and a fresh 128-entry LRU per candidate graph. Every DOT string matched the original. Median paired graph_dot speedup was 4.324x for sns:publish misses (minimum 4.095x) and 3.493x for lambda:invoke hits (minimum 3.192x, same parameters for timing only). This measures graph generation alone. Keep results local to one graph, preserve the module-level aws_icon patch point and public graph_dot(definition) signature, and address S2 separately.

### ci-wins (disproved) Poetry cache savings remain unverified

The workflow installs Poetry after setup-python on Python 3.14. The local Python 3.12 warm install excludes Actions cache lookup, transfer and save costs. No verified net gain warrants changing the job. Both action tags match actions.lock.

WORKFLOW_ACTIONS_LOCK_NEEDED: no

## Scope and verification

Reviewed all six Stage 1 files, 11 Python modules, both tests, README, package entry point, CI and action lock. The CLI handler calls graph_dot directly. The asset package re-exports the aws_icon module. Preserve all recorded exports, signatures and CLI behavior. No victim sleeps or test timing changes apply. All 17 unittest discovery tests passed without skips on Python 3.12.14. Local probes used Pydantic 2.13.4, below the project's declared 2.14.4 minimum. Timing results are specific to this environment.

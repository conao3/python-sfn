# CI execution time

One conditional opportunity in `.github/workflows/ci.yml`. The test job installs locked dependencies without an explicit cache. Install Poetry before setup-python's Poetry cache lookup, keeping the same Python interpreter for project installation. Key the environment by runner, Python, Poetry and poetry.lock. Keep the install step to reconcile the restored environment.

On Codex Cloud with Python 3.12.14 and Poetry 2.5.3, `time poetry install --no-interaction` took 3.476 s with a fresh POETRY_CACHE_DIR (16 installs), then 0.838 s and 0.904 s reusing the environment. The mean warm time of 0.871 s leaves **2.605 s per hit** before cache overhead. The separate pipx installation took 1.555 s and remains common to both paths. Queue time is excluded.

CI uses Python 3.14. Net savings on Actions are unknown. Keep the workflow unchanged unless restore and lookup cost less than the measured margin and hits offset save costs on misses.

The single job has per-ref cancellation, a 15-minute timeout, Graphviz for rendering tests and one package build. No Nix, Cargo, forced serial builds, duplicate builds or explicit source builds of tools. Both action references use release tags matching actions.lock.

WORKFLOW_ACTIONS_LOCK_NEEDED: no

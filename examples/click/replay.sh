#!/bin/sh
set -eu

usage() {
    echo 'Usage: sh examples/click/replay.sh [--full]'
}

case "$#" in
    0) full=no ;;
    1) case "$1" in
        --full) full=yes ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac ;;
    *) usage >&2; exit 2 ;;
esac

example_dir=$(CDPATH='' cd "$(dirname "$0")" && pwd)
for tool in git uv; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        echo "Install $tool and run the replay again." >&2
        exit 2
    fi
done

run_dir=$(mktemp -d "${TMPDIR:-/tmp}/shop-traveler.XXXXXX")
echo "Replay checkout and test logs: $run_dir"
base=fd183b2ced1cb5857784fe7fb22f4982f671f098
test_node=tests/test_options.py::test_invalid_option_envvar_hint
git -c advice.detachedHead=false clone --quiet --depth 1 --branch 8.2.1 \
    https://github.com/pallets/click.git "$run_dir/click"
cd "$run_dir/click"
if [ "$(git rev-parse HEAD)" != "$base" ]; then
    echo "Click 8.2.1 resolved to an unexpected revision. Expected $base." >&2
    exit 1
fi

tox_run() {
    uv run --python 3.13 --locked tox run -e "$@"
}

echo 'Applying the regression test to the affected release.'
git apply --include=tests/test_options.py "$example_dir/replay.patch"
if tox_run py3.13 -- "$test_node" >"$run_dir/before.log" 2>&1; then
    echo "Expected the original defect. Inspect $run_dir/before.log." >&2
    exit 1
fi
if ! grep -Fq '1 failed, 1 passed' "$run_dir/before.log" ||
   ! grep -Fq "env var: 'None'" "$run_dir/before.log"; then
    tail -n 25 "$run_dir/before.log" >&2
    echo "The run failed for an unexpected reason. Inspect $run_dir/before.log." >&2
    exit 1
fi
echo "Before: reproduced the spurious 'None' hint. One case failed and one passed."

echo 'Applying the repair and rerunning the same cases.'
git apply --exclude=tests/test_options.py "$example_dir/replay.patch"
if ! tox_run py3.13 -- "$test_node" >"$run_dir/after.log" 2>&1 ||
   ! grep -Fq '2 passed' "$run_dir/after.log"; then
    tail -n 25 "$run_dir/after.log" >&2
    exit 1
fi
echo 'After: both cases passed.'
if [ "$full" = yes ]; then
    tox_run py3.13
    tox_run typing
fi

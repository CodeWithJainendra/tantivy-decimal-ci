#!/bin/bash
# Runs inside the task image, network off. U = 0 or 1000, CFG = sol or nosol.
set -uo pipefail
cd /app
git config --global --add safe.directory /app
git apply /in/test.patch || exit 9
if [ "$CFG" = sol ]; then git apply /in/solution.patch || exit 9; fi
run=()
if [ "$U" = 1000 ]; then
    chown -R 1000:1000 /app /out
    run=(setpriv --reuid=1000 --regid=1000 --clear-groups env HOME=/tmp)
fi
export CARGO_NET_OFFLINE=true CARGO_BUILD_JOBS=4
for m in base new; do
    rc=0
    "${run[@]}" ./test.sh "$m" --output_path "/out/$m.xml" > "/out/$m.log" 2>&1 || rc=$?
    echo "$rc" > "/out/$m.rc"
    echo "test.sh $m rc=$rc"
done

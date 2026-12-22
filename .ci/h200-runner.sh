#!/bin/bash
# h200-runner.sh <owner/repo> : run ON the H200 as root, by the repository owner.
# Registers a repository-level self-hosted runner (labels self-hosted,h200) for that repo only,
# under its own unprivileged user `ghrunner` (not in the docker group), with its work dir in /data/ghrunner.
# The owner passes the one-hour registration token from the repo page (Settings > Actions > Runners >
# New self-hosted runner) as RUNNER_TOKEN, or this fetches one with `gh` if gh is logged in. Nothing is stored.
# Remove later with:  sudo -u ghrunner /data/ghrunner/svc.sh stop/uninstall  and  ./config.sh remove.
set -euo pipefail
repo=${1:?owner/repo}
V=2.330.0   # actions/runner release; update if GitHub refuses an old runner
id ghrunner >/dev/null 2>&1 || useradd -m -s /bin/bash ghrunner
mkdir -p /data/ghrunner && chown ghrunner:ghrunner /data/ghrunner
cd /data/ghrunner
if [ ! -x ./config.sh ]; then
  sudo -u ghrunner curl -fsSL -o runner.tgz "https://github.com/actions/runner/releases/download/v$V/actions-runner-linux-x64-$V.tar.gz"
  sudo -u ghrunner tar xzf runner.tgz && rm -f runner.tgz
fi
# Toolchains for jobs on this runner, inside ghrunner's home and /data/ghrunner only.
sudo -u ghrunner bash -c 'command -v ~/.cargo/bin/rustup >/dev/null || curl -fsSL https://sh.rustup.rs | sh -s -- -y --default-toolchain none --profile minimal'
NODE=v24.11.0
[ -x /data/ghrunner/node/bin/node ] || { sudo -u ghrunner curl -fsSL -o node.tar.xz "https://nodejs.org/dist/$NODE/node-$NODE-linux-x64.tar.xz" \
  && sudo -u ghrunner mkdir -p node && sudo -u ghrunner tar xJf node.tar.xz -C node --strip-components=1 && rm -f node.tar.xz; }
sudo -u ghrunner bash -c 'echo "/home/ghrunner/.cargo/bin:/data/ghrunner/node/bin:/usr/local/bin:/usr/bin:/bin" > /data/ghrunner/.path'
tok=${RUNNER_TOKEN:-}
[ -n "$tok" ] || tok=$(gh api -X POST "repos/$repo/actions/runners/registration-token" --jq .token)
sudo -u ghrunner ./config.sh --unattended --url "https://github.com/$repo" --token "$tok" \
  --name h200 --labels h200 --work _work --replace
unset tok
./svc.sh install ghrunner && ./svc.sh start
echo "runner h200 registered for $repo"

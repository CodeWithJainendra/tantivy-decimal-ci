#!/bin/bash
# lockdown.sh <owner/repo>: repository settings for this CI repo (run once after creating it).
set -euo pipefail
r=${1:?owner/repo}
# Workflows from forks and outside contributors never run without the owner's approval.
gh api -X PUT "repos/$r/actions/permissions/fork-pr-contributor-approval" -f approval_policy=all_external_contributors
# Only GitHub's own actions (checkout, upload-artifact) may run.
gh api -X PUT "repos/$r/actions/permissions" -F enabled=true -f allowed_actions=selected
gh api -X PUT "repos/$r/actions/permissions/selected-actions" -F github_owned_allowed=true -F verified_allowed=false
# The workflow token is read-only and cannot approve pull requests.
gh api -X PUT "repos/$r/actions/permissions/workflow" -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false
# No issues, wiki or projects on this throwaway repo.
gh api -X PATCH "repos/$r" -F has_issues=false -F has_wiki=false -F has_projects=false > /dev/null
echo "locked down $r"

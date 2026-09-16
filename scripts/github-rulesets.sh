#!/usr/bin/env bash
# Branch-protection rulesets for this repository (merged-plan X-G1, root WS-08).
#
# Until a ruleset is active every CI result on `main` is advisory: a red gate does not
# block a merge, which is the recorded cost of PR #62 landing on pending checks.
#
# Scope is `main` only by default, per the owner decision of 2026-09-16. `develop` is
# left open on purpose because AGENTS.md lands every lane's PR there; requiring an
# up-to-date branch on it would add a rebase gate to each of them. Widen with
# `--branches main,develop`.
#
# The required checks are read out of .github/workflows/ci.yml at run time so the
# ruleset cannot drift away from the workflows unnoticed. Jobs in nightly.yml are
# excluded deliberately: a scheduled check never reports on a pull request, so naming
# one there as required would block every merge to the branch forever.
#
# Dry run by default. Nothing is written without --apply.
#
# Usage:
#   ./scripts/github-rulesets.sh                          show state + payload, write nothing
#   ./scripts/github-rulesets.sh --apply                  create or update the ruleset on main
#   ./scripts/github-rulesets.sh --branches main,develop --apply
#   ./scripts/github-rulesets.sh --approvals 1 --apply    also need a human approval
#   ./scripts/github-rulesets.sh --enforcement evaluate --apply   shadow mode, blocks nothing
#   ./scripts/github-rulesets.sh --no-strict --apply      stop requiring an up-to-date branch
#   ./scripts/github-rulesets.sh --allow-admin-bypass --apply   admins bypass the ruleset
#   ./scripts/github-rulesets.sh --checks 'Tests (pytest)' --apply   explicit checks, no ci.yml read

set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT" || exit 1

RED=$'\033[0;31m'
GREEN=$'\033[0;32m'
YELLOW=$'\033[0;33m'
BOLD=$'\033[1m'
RESET=$'\033[0m'

CI_WORKFLOW=".github/workflows/ci.yml"
RULESET_NAME="Protect main - quality gates"
BRANCHES_CSV="main"
ENFORCEMENT="active"
APPROVALS="0"
STRICT="true"
ADMIN_BYPASS="false"
APPLY="false"
CHECKS=()

die() {
    printf '%s\n' "${RED}error:${RESET} $*" >&2
    exit 1
}

usage() {
    sed -n '2,28p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

while [ $# -gt 0 ]; do
    case "$1" in
        --apply) APPLY="true" ;;
        --branches) [ $# -ge 2 ] || die "--branches needs a comma-separated list"
            BRANCHES_CSV="$2"; shift ;;
        --enforcement) [ $# -ge 2 ] || die "--enforcement needs active, evaluate, or disabled"
            ENFORCEMENT="$2"; shift ;;
        --approvals) [ $# -ge 2 ] || die "--approvals needs a number"
            [[ "$2" =~ ^[0-6]$ ]] || die "--approvals accepts 0 through 6"
            APPROVALS="$2"; shift ;;
        --name) [ $# -ge 2 ] || die "--name needs the ruleset name"
            RULESET_NAME="$2"; shift ;;
        --checks) [ $# -ge 2 ] || die "--checks needs a check context name"
            CHECKS+=("$2"); shift ;;
        --no-strict) STRICT="false" ;;
        --allow-admin-bypass) ADMIN_BYPASS="true" ;;
        -h|--help) usage; exit 0 ;;
        *) die "unknown argument: $1 (see --help)" ;;
    esac
    shift
done

case "$ENFORCEMENT" in
    active | evaluate | disabled) ;;
    *) die "invalid --enforcement '$ENFORCEMENT'" ;;
esac

command -v gh >/dev/null 2>&1 || die "gh is required"
command -v jq >/dev/null 2>&1 || die "jq is required"

# Every rule here is a repository-settings write, so fail early with a clear message
# instead of a 403 from the API once the payload is built.
if [ "$APPLY" = "true" ]; then
    is_admin="$(gh api 'repos/{owner}/{repo}' --jq '.permissions.admin' 2>/dev/null)" \
        || die "gh cannot read the repository; check auth with: gh auth status"
    [ "$is_admin" = "true" ] || die "the active gh account is not an admin of this repository"
fi

# Job contexts come from the explicit `name:` when present, otherwise from the job key.
derive_checks() {
    [ -f "$CI_WORKFLOW" ] || die "$CI_WORKFLOW not found"
    awk '
        /^jobs:[[:space:]]*$/ { injobs = 1; next }
        injobs && /^  [A-Za-z0-9_.-]+:[[:space:]]*$/ {
            if (job != "") print job
            job = $0
            sub(/^[[:space:]]+/, "", job)
            sub(/:$/, "", job)
            next
        }
        injobs && /^    name:[[:space:]]+/ {
            name = $0
            sub(/^    name:[[:space:]]*/, "", name)
            job = name
        }
        END { if (job != "") print job }
    ' "$CI_WORKFLOW"
}

if [ ${#CHECKS[@]} -eq 0 ]; then
    mapfile -t CHECKS < <(derive_checks)
fi
[ ${#CHECKS[@]} -gt 0 ] || die "no required checks found; pass --checks or fix $CI_WORKFLOW"

IFS=',' read -r -a BRANCHES <<<"$BRANCHES_CSV"

payload="$(
    jq -n \
        --arg name "$RULESET_NAME" \
        --arg enforcement "$ENFORCEMENT" \
        --argjson approvals "$APPROVALS" \
        --argjson strict "$STRICT" \
        --argjson admin_bypass "$ADMIN_BYPASS" \
        --argjson include "$(printf '%s\n' "${BRANCHES[@]}" | jq -R 'sub("^refs/heads/";"")' \
            | jq -s 'map("refs/heads/" + .)')" \
        --argjson checks "$(printf '%s\n' "${CHECKS[@]}" | jq -R . | jq -s 'map({context: .})')" \
        '{
            name: $name,
            target: "branch",
            enforcement: $enforcement,
            conditions: { ref_name: { include: $include, exclude: [] } },
            rules: [
                {
                    type: "pull_request",
                    parameters: {
                        required_approving_review_count: $approvals,
                        dismiss_stale_reviews_on_push: true,
                        require_code_owner_review: false,
                        require_last_push_approval: false,
                        required_review_thread_resolution: false,
                        allowed_merge_methods: ["merge", "squash", "rebase"]
                    }
                },
                {
                    type: "required_status_checks",
                    parameters: {
                        strict_required_status_checks_policy: $strict,
                        required_status_checks: $checks
                    }
                },
                { type: "non_fast_forward" },
                { type: "deletion" }
            ],
            bypass_actors: (
                if $admin_bypass then
                    [{ actor_id: 5, actor_type: "RepositoryRole", bypass_mode: "always" }]
                else [] end
            )
        }
    '
)" || die "could not build the payload"

printf '\n%s=== current state ===%s\n' "$BOLD" "$RESET"
existing="$(gh api 'repos/{owner}/{repo}/rulesets' 2>/dev/null)" || existing="[]"
if [ "$(printf '%s\n' "$existing" | jq 'length')" = "0" ]; then
    printf 'no rulesets\n'
else
    printf '%s\n' "$existing" | jq -r '.[] | "ruleset: \(.name)  enforcement: \(.enforcement)  id: \(.id)"'
fi
printf '%s\n' "$existing" | jq -e --arg n "$RULESET_NAME" 'any(.[]; .name == $n)' >/dev/null \
    && existing_id="$(printf '%s\n' "$existing" | jq -r --arg n "$RULESET_NAME" \
        '.[] | select(.name == $n) | .id')" \
    && printf '  %s\"%s\" already exists (id %s); it will be updated.%s\n' "$YELLOW" \
        "$RULESET_NAME" "$existing_id" "$RESET"

printf '\n%s=== required checks (%d, from %s) ===%s\n' "$BOLD" "${#CHECKS[@]}" "$CI_WORKFLOW" "$RESET"
printf '  %s\n' "${CHECKS[@]}"

printf '\n%s=== payload ===%s\n' "$BOLD" "$RESET"
printf '%s\n' "$payload" | jq .

if [ "$APPLY" != "true" ]; then
    printf '\n%sDry run.%s Nothing was written. Re-run with --apply.\n' "$YELLOW" "$RESET"
    exit 0
fi

if [ "${existing_id:-}" != "" ]; then
    # PUT, not PATCH: GitHub 404s a PATCH on repository rulesets even with a valid id,
    # because that verb exists only on the org endpoint. The payload is the complete
    # desired state, so replacing the ruleset is what is meant anyway.
    method="PUT"
    endpoint="repos/{owner}/{repo}/rulesets/$existing_id"
    action="updated"
else
    method="POST"
    endpoint="repos/{owner}/{repo}/rulesets"
    action="created"
fi

if ! rule_id="$(printf '%s\n' "$payload" | gh api --method "$method" "$endpoint" --input - --jq '.id')"; then
    die "the $method to $endpoint failed; nothing was changed"
fi

printf '%sRuleset %s (id %s).%s\n' "${GREEN}$BOLD" "$action" "$rule_id" "$RESET"
# Read back by id: the collection endpoint omits `conditions`, so it cannot confirm
# which branches the ruleset actually applies to.
gh api "repos/{owner}/{repo}/rulesets/$rule_id" \
    | jq -r '"name: \(.name)\nenforcement: \(.enforcement)\nbranches: \(.conditions.ref_name.include | join(", "))\napprovals required: \(.rules[] | select(.type == "pull_request").parameters.required_approving_review_count)\nup-to-date required: \(.rules[] | select(.type == "required_status_checks").parameters.strict_required_status_checks_policy)\nrequired checks: \([.rules[] | select(.type == "required_status_checks").parameters.required_status_checks[].context] | join(", "))\nbypass actors: \(if (.bypass_actors | length) == 0 then "none" else (.bypass_actors | tostring) end)"'

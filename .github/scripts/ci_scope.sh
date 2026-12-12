#!/usr/bin/env bash
# Classify tracked changes; never execute changed paths or read secrets.
set -euo pipefail

reset_scope() {
  tests=false; security=false; chatgpt=false; packages=false
  evaluation=false; python_audit=false; providers=false
  native=false; compose=false; maven_audit=false
}
full_scope() {
  tests=true; security=true; chatgpt=true; packages=true
  evaluation=true; python_audit=true; providers=true
  native=true; compose=true; maven_audit=true
}
classify() {
  local path="$1"
  # Keep package classification synchronized with installer.CORE_DIRS/CORE_FILES.
  case "$path" in
    AGENTS.md|SOURCES.md|SECURITY.md|CHANGELOG.md|README.md|SKILL.md|LICENSE|NOTICE|agents/*|engines/*|policies/*|prompts/*|references/*|scripts/*|templates/*|adapters/*|docs/*|benchmarks/*|evals/*|skills/*) chatgpt=true ;;
  esac
  case "$path" in
    *.py|*.sh|*.gradle|*.gradle.kts|*.kt|*.java|*.xml|*.json|*.yml|*.yaml|*.toml|*.properties|requirements*.txt|tests/*|templates/*|policies/*|skills/*|references/*|docs/*|SKILL.md) tests=true ;;
  esac
  case "$path" in
    *.py|*.sh|*.js|*.cjs|*.mjs|*.gradle|*.gradle.kts|*.kt|*.java|*.xml|*.yml|*.yaml|.github/security/*|requirements*.txt) security=true ;;
  esac
  case "$path" in
    requirements*.txt|scripts/audit_dependencies.py|scripts/supply_chain.py|.github/workflows/skill-validation.yml) python_audit=true; tests=true ;;
  esac
  case "$path" in
    engines/*discovery*|engines/resource_*|engines/__init__.py|engines/common.py|engines/brand.py|engines/design.py|scripts/verify_live_resources.py|scripts/*readonly_probe.py|references/external-capabilities.*|references/skill-catalog.json) providers=true ;;
  esac
  case "$path" in
    templates/native-kotlin/*|scripts/create_project.py|engines/creative_project.py|engines/creative_palette.py|templates/quality/creative-project.json|scripts/toolchain_contract.py|references/starter-toolchain.json|.github/workflows/live-validation.yml) native=true; compose=true ;;
    templates/jetpack-compose/*) compose=true ;;
  esac
  case "$path" in
    templates/*/*.gradle*|templates/*/gradle.properties|templates/*/app/build.gradle*|templates/*/gradle/*|references/starter-toolchain.json|scripts/audit_dependencies.py|scripts/supply_chain.py|scripts/resolved-inventory.init.gradle) maven_audit=true ;;
  esac
  case "$path" in
    scripts/audit_dependencies.py|scripts/supply_chain.py|scripts/resolved-inventory.init.gradle) native=true; compose=true ;;
    .github/scripts/ci_scope.sh|.github/workflows/skill-validation.yml|.github/workflows/security-validation.yml) tests=true; security=true ;;
    .github/workflows/live-validation.yml) providers=true; maven_audit=true ;;
  esac
}
self_test() {
  reset_scope; classify README.md
  [[ "$chatgpt:$tests:$security:$native:$packages" == true:false:false:false:false ]]
  reset_scope; classify tests/test_build_intelligence.py
  [[ "$tests:$security:$chatgpt:$native:$python_audit" == true:true:false:false:false ]]
  reset_scope; classify .github/security/exceptions.json
  [[ "$tests:$security:$chatgpt:$native" == true:true:false:false ]]
  reset_scope; classify engines/resource_discovery.py
  [[ "$tests:$security:$chatgpt:$providers:$native:$compose" == true:true:true:true:false:false ]]
  reset_scope; classify engines/common.py
  [[ "$providers:$native:$compose" == true:false:false ]]
  reset_scope; classify engines/creative_project.py
  [[ "$tests:$security:$chatgpt:$native:$compose:$maven_audit" == true:true:true:true:true:false ]]
  reset_scope; classify templates/jetpack-compose/app/build.gradle.kts
  [[ "$tests:$security:$chatgpt:$native:$compose:$maven_audit" == true:true:true:false:true:true ]]
  reset_scope; classify templates/native-kotlin/app/build.gradle.kts
  [[ "$native:$compose:$maven_audit" == true:true:true ]]
  reset_scope; classify requirements-ci.txt
  [[ "$tests:$security:$python_audit:$native" == true:true:true:false ]]
  reset_scope; full_scope
  [[ "$tests:$security:$chatgpt:$packages:$evaluation:$python_audit:$providers:$native:$compose:$maven_audit" == true:true:true:true:true:true:true:true:true:true ]]
  echo 'CI_SCOPE_SELF_TEST_PASSED'
}
if [[ "${1:-}" == --self-test ]]; then self_test; exit; fi
reset_scope
if [[ "${GITHUB_EVENT_NAME:-}" == workflow_dispatch ]]; then
  case "${CI_MODE:-full}" in
    full) full_scope ;;
    tests) tests=true ;;
    security) security=true ;;
    chatgpt) chatgpt=true ;;
    packages) chatgpt=true; packages=true ;;
    dependencies) python_audit=true; maven_audit=true; native=true; compose=true ;;
    evaluation) evaluation=true ;;
    *) echo 'Unknown CI mode' >&2; exit 2 ;;
  esac
elif [[ "${GITHUB_REF:-}" == refs/heads/main ]]; then
  full_scope
else
  changes="$(mktemp)"
  trap 'rm -f -- "$changes"' EXIT
  # Compare full commits, including deleted/renamed files. Unknown base is conservative.
  if [[ "${BASE_SHA:-}" =~ ^[0-9a-f]{40}$ ]] &&
     git cat-file -e "$BASE_SHA^{commit}" 2>/dev/null &&
     git diff --name-only --no-renames -z "$BASE_SHA" HEAD > "$changes"; then
    while IFS= read -r -d '' path; do classify "$path"; done < "$changes"
    # A new target version is explicit release preparation, not ordinary dev CI.
    # Read data only; do not execute changed source. No public scan or model call.
    if [[ "${GITHUB_EVENT_NAME:-}" == push && "${GITHUB_REF:-}" == refs/heads/dev ]] &&
       ! git diff --quiet "$BASE_SHA" HEAD -- references/multi-skill-manifest.json; then
      previous_version="$(git show "$BASE_SHA:references/multi-skill-manifest.json" | python3 -c 'import json,sys; print(json.load(sys.stdin)["target_version"])')"
      current_version="$(python3 -c 'import json; print(json.load(open("references/multi-skill-manifest.json", encoding="utf-8"))["target_version"])')"
      if [[ "$previous_version" != "$current_version" ]]; then
        full_scope
        evaluation=false
        echo 'VERSION_TRANSITION_FULL_TECHNICAL_CI'
      fi
    fi
  else
    full_scope
    # Development fallback never implicitly creates optional distribution packages.
    packages=false; evaluation=false
  fi
fi
variants='[]'
if [[ "$native" == true ]]; then variants='["native","compose"]'
elif [[ "$compose" == true ]]; then variants='["compose"]'; fi
for key in tests security chatgpt packages evaluation python_audit providers maven_audit variants; do
  printf '%s=%s\n' "$key" "${!key}" >> "${GITHUB_OUTPUT:?}"
  printf '%s=%s\n' "$key" "${!key}"
done

#!/usr/bin/env bash
# ==============================================================================
# Universal AI Development Framework - Project Scaffolder & Generator
# ==============================================================================
# Usage:
#   ./scripts/create_new_project.sh --name smart_bot --target /path/to/smart_bot --profiles python,docker
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEMPLATE_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

PROJECT_NAME=""
TARGET_DIR=""
PROFILES="python,docker"

print_usage() {
    cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Options:
  -n, --name NAME       Project name (required)
  -t, --target PATH     Target project directory (required)
  -p, --profiles LIST   Comma-separated active profiles (default: python,docker)
                        Available: python, typescript, docker, n8n, supabase
  -h, --help            Show this help message and exit

Example:
  $(basename "$0") --name smart_bot --target /home/ingvar/Antigravity/smart_bot --profiles python,docker
EOF
}

# Parse CLI options
while [[ $# -gt 0 ]]; do
    case "$1" in
        -n|--name)
            PROJECT_NAME="$2"
            shift 2
            ;;
        -t|--target)
            TARGET_DIR="$2"
            shift 2
            ;;
        -p|--profiles)
            PROFILES="$2"
            shift 2
            ;;
        -h|--help)
            print_usage
            exit 0
            ;;
        *)
            echo "Error: Unknown argument: $1" >&2
            print_usage
            exit 1
            ;;
    esac
done

if [[ -z "${PROJECT_NAME}" || -z "${TARGET_DIR}" ]]; then
    echo "Error: Both --name and --target arguments are required." >&2
    print_usage
    exit 1
fi

echo "================================================================="
echo "  Universal AI Development Framework - Scaffolding Project       "
echo "================================================================="
echo "▶ Project Name: ${PROJECT_NAME}"
echo "▶ Target Path:  ${TARGET_DIR}"
echo "▶ Profiles:     ${PROFILES}"
echo "-----------------------------------------------------------------"

# Create target directory
mkdir -p "${TARGET_DIR}"
TARGET_DIR="$(cd "${TARGET_DIR}" && pwd)"

echo "▶ Copying standard core files..."
# Copy root configurations
cp "${TEMPLATE_ROOT}/GEMINI.md" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/CONTRIBUTING.md" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/.gitignore" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/.pre-commit-config.yaml" "${TARGET_DIR}/"

# Copy directories
mkdir -p "${TARGET_DIR}/.agents" "${TARGET_DIR}/.gemini" "${TARGET_DIR}/standards" "${TARGET_DIR}/config" "${TARGET_DIR}/scripts" "${TARGET_DIR}/locales" "${TARGET_DIR}/.github"

cp -r "${TEMPLATE_ROOT}/.agents/." "${TARGET_DIR}/.agents/"
cp -r "${TEMPLATE_ROOT}/.gemini/." "${TARGET_DIR}/.gemini/"
cp -r "${TEMPLATE_ROOT}/standards/." "${TARGET_DIR}/standards/"
cp -r "${TEMPLATE_ROOT}/locales/." "${TARGET_DIR}/locales/"
cp -r "${TEMPLATE_ROOT}/scripts/." "${TARGET_DIR}/scripts/"
cp -r "${TEMPLATE_ROOT}/.github/." "${TARGET_DIR}/.github/"
cp "${TEMPLATE_ROOT}/config/i18n-policy.json" "${TARGET_DIR}/config/"

# Build custom project-profile.json
echo "▶ Configuring project-profile.json..."
IFS=',' read -r -a PROFILE_ARRAY <<< "${PROFILES}"
JSON_PROFILES="["
FIRST=true
for p in "${PROFILE_ARRAY[@]}"; do
    clean_p="$(echo "$p" | xargs)"
    if [ "$FIRST" = true ]; then
        JSON_PROFILES="${JSON_PROFILES}\"${clean_p}\""
        FIRST=false
    else
        JSON_PROFILES="${JSON_PROFILES}, \"${clean_p}\""
    fi
done
JSON_PROFILES="${JSON_PROFILES}]"

cat <<EOF > "${TARGET_DIR}/config/project-profile.json"
{
  "\$schema": "https://json-schema.org/draft/2020-12/schema",
  "project": "${PROJECT_NAME}",
  "profiles": ${JSON_PROFILES},
  "localization": {
    "enabled": true,
    "default": "en",
    "supported": [
      "en",
      "de",
      "fr",
      "fi",
      "ru",
      "ka"
    ],
    "policyFile": "config/i18n-policy.json"
  },
  "quality": {
    "pre_commit": true,
    "tests_required": true,
    "security_checks": true
  }
}
EOF

# Generate base README.md for new project
cat <<EOF > "${TARGET_DIR}/README.md"
# ${PROJECT_NAME}

Autonomous AI application developed under the **Universal AI Development Standard**.

## Active Technology Profiles
- ${PROFILES}

## Quality & Standards
- **AI Directives**: [\`GEMINI.md\`](./GEMINI.md) and [\`.agents/rules/\`](./.agents/rules/)
- **Technology Standards**: [\`standards/\`](./standards/)
- **Multilingual Support**: [\`locales/\`](./locales/) (en, de, fr, fi, ru, ka)
- **Pre-Commit Enforcement**: [\`.pre-commit-config.yaml\`](./.pre-commit-config.yaml)

## Quick Start
\`\`\`bash
# Install Git hooks and run initial validation
./scripts/install_hooks.sh

# Run project validation suite
python3 scripts/validate_project.py
\`\`\`
EOF

# Ensure all scripts are executable
chmod +x "${TARGET_DIR}/scripts/"*.sh "${TARGET_DIR}/scripts/"*.py

echo "▶ Initializing Git repository and activating pre-commit in destination..."
(
    cd "${TARGET_DIR}"
    ./scripts/install_hooks.sh
)

echo "================================================================="
echo "✓ Successfully scaffolded project '${PROJECT_NAME}' at:"
echo "  ${TARGET_DIR}"
echo "================================================================="

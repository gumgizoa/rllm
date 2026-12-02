#!/usr/bin/env bash
# Apply the eval recipe's LiteLLM patches to the installed litellm package.
#
# rLLM pins litellm==1.83.0 (pyproject [tool.uv] override-dependencies), so the Claude 5.x fixes of later
# releases are backported as a patch instead of upgrading, which would move the gateway and eval proxy too.
# patches/litellm-1.83.0-claude-5.patch (header lists what it changes) touches only the Anthropic provider
# and only Claude 5.x models (and the "extra_body" key, which 1.83.0 sent as-is and the API rejected), so
# calls that work on 1.83.0 are unchanged. The AI-DLC user-simulator (recipe/eval/aidlc) needs it.
#
# Idempotent: a patch already applied is detected and skipped. Reinstalling litellm (e.g. uv sync) drops it.
#
#   bash recipe/eval/scripts/apply_litellm_patches.sh          # apply
#   bash recipe/eval/scripts/apply_litellm_patches.sh --revert # undo
#   bash recipe/eval/scripts/apply_litellm_patches.sh --check  # report only
#
# PYTHON selects the environment (default: python on PATH, e.g. the activated rllm .venv).

set -euo pipefail

RECIPE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PATCH_DIR="${RECIPE_DIR}/patches"
MODE="${1:-apply}"
PY="${PYTHON:-python}"

LITELLM_ROOT="$("${PY}" -c 'import os, litellm; print(os.path.dirname(os.path.dirname(litellm.__file__)))')"
VERSION="$("${PY}" -c 'import importlib.metadata as m; print(m.version("litellm"))')"
echo "litellm root: ${LITELLM_ROOT}"
echo "litellm version: ${VERSION}"

shopt -s nullglob
for patch_file in "${PATCH_DIR}"/litellm-*.patch; do
    name="$(basename "${patch_file}")"
    case "${name}" in
        litellm-"${VERSION}"-*) ;;
        *) echo "  ${name}: for another litellm version, skipped"; continue ;;
    esac
    applied=0
    patch -p1 -R --dry-run --force -s -i "${patch_file}" -d "${LITELLM_ROOT}" >/dev/null 2>&1 && applied=1

    case "${MODE}" in
        --check)
            echo "  ${name}: $([ "${applied}" = 1 ] && echo APPLIED || echo "NOT APPLIED")"
            ;;
        --revert)
            if [ "${applied}" = 1 ]; then
                patch -p1 -R -s -i "${patch_file}" -d "${LITELLM_ROOT}"
                echo "  ${name}: reverted"
            else
                echo "  ${name}: not applied, nothing to revert"
            fi
            ;;
        apply)
            if [ "${applied}" = 1 ]; then
                echo "  ${name}: already applied"
            elif patch -p1 --dry-run --force -s -i "${patch_file}" -d "${LITELLM_ROOT}" >/dev/null 2>&1; then
                patch -p1 -s -i "${patch_file}" -d "${LITELLM_ROOT}"
                echo "  ${name}: applied"
            else
                echo "  ${name}: FAILED to apply -- the installed litellm files differ from ${VERSION} as released"
                echo "      (reinstall litellm==${VERSION} and rerun). Inspect with:"
                echo "      patch -p1 --dry-run -i ${patch_file} -d ${LITELLM_ROOT}"
                exit 1
            fi
            ;;
        *)
            echo "usage: $0 [apply|--revert|--check]" >&2; exit 2 ;;
    esac
done

if [ "${MODE}" = "apply" ]; then
    "${PY}" - <<'PY'
from litellm.llms.anthropic.common_utils import AnthropicModelInfo
print("import check OK, claude-sonnet-5-5 recognized:", AnthropicModelInfo._is_claude_5_model("claude-sonnet-5-5"))
PY
fi

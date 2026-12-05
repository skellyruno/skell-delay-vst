#!/usr/bin/env bash
set -euo pipefail

# CMake builds VST3 only. Don't let an absent optional format turn a passing
# VST3 validation into a failed job, or a broad search choose the inner module.
bundle="${2:-build/DelayPlugin_artefacts/Release/VST3/Skell-Delay.vst3}"
if [[ ! -d "$bundle/Contents" ]]; then
  echo "Expected VST3 bundle is missing: $bundle" >&2
  exit 1
fi
echo "Validating $bundle"
case "${1:?runner OS required}" in
  macOS) exec ./pluginval.app/Contents/MacOS/pluginval --strictness-level 10 --validate-in-process "$bundle" ;;
  Linux) exec xvfb-run -a ./pluginval --strictness-level 10 --validate-in-process "$bundle" ;;
  *) echo "Unsupported cross-platform validation runner: $1" >&2; exit 2 ;;
esac

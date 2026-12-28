#!/usr/bin/env bash
# Verify the baseline independently of any local tracking branch.
set -euo pipefail
cd "$(dirname "$0")/.."
base=b6336ef4a19c1129b2716c76dc913fb35d3057bc
tree=998ae704c91f399a669a22a8d6f29dcf8618040a
if ! git cat-file -e "$base^{commit}" 2>/dev/null; then
    git fetch --no-tags --depth=1 https://github.com/element-hq/element-x-ios.git "$base"
fi
[[ $(git rev-parse "$base^{tree}") == "$tree" ]] || exit 1
echo "Element X iOS release/26.12.3: $base"
echo "Pressgram: $(git rev-parse HEAD)"
git diff --no-ext-diff --no-textconv --name-status "$base" --

# This is a regression check, not an assessment of all data flows.
paths=(
    ElementX/Sources NSE/Sources ShareExtension/Sources
    ':(exclude)ElementX/Sources/Application/Settings/AppSettings.swift'
    Components/BuildExtensions Components/MapLibre compound-ios/Sources
    compound-ios/Package.swift compound-ios/Package.resolved Package.swift Package.resolved
    ElementX.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved
)
git diff --no-ext-diff --no-textconv --exit-code --stat "$base" -- "${paths[@]}"
if [[ -n $(git ls-files --others --exclude-standard -- "${paths[@]}") ]]; then
    echo "Untracked files in protected source directories." >&2
    exit 1
fi
python3 - "$base" <<'PY'
import subprocess
import sys
from pathlib import Path

config = Path("project.yml").read_bytes()
upstream = subprocess.check_output(["git", "show", sys.argv[1] + ":project.yml"])
if config.partition(b"\npackages:\n")[2] != upstream.partition(b"\npackages:\n")[2]:
    sys.exit("Unexpected Swift package configuration")
secrets = Path("Components/Secrets/Secrets.swift").read_text()
fields = ("sentryDSN", "sentryRustDSN", "postHogHost", "postHogAPIKey", "rageshakeURL", "mapLibreAPIKey")
expected = ["nonisolated enum Secrets {", *(f"    static let {name}: String? = nil" for name in fields), "}"]
if secrets.splitlines() != expected:
    sys.exit("Expected disabled diagnostics and map service configuration")
PY
echo "Protected paths match the upstream tree."

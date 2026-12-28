#!/usr/bin/env bash
# Build without contacting App Store Connect or using distribution credentials.
set -euo pipefail
cd "$(dirname "$0")/.."
mode=${1:-simulator}
case "$mode" in
    simulator|device) ;;
    *) echo "Usage: bash ci_scripts/pressgram.sh [simulator|device]" >&2; exit 2 ;;
esac
[[ $(uname -s) == Darwin && $(uname -m) == arm64 ]] ||
    { echo "Requires macOS arm64 and Xcode 27.2 or newer." >&2; exit 2; }
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode_27.2.app/Contents/Developer}"
out="$PWD/build/pressgram/$mode"
mkdir -p "$out"
xcodebuild -version
bash ci_scripts/verify_source.sh | tee "$out/sources.txt"

# Fetch just the upstream preview media. Do not fetch the test snapshot archives.
git lfs install --local --skip-repo
git lfs fetch --include="Components/DevelopmentAssets/Media/**" --exclude="" \
    https://github.com/element-hq/element-x-ios.git b6336ef4a19c1129b2716c76dc913fb35d3057bc
git lfs checkout "Components/DevelopmentAssets/Media/**"
if grep -rlq '^version https://git-lfs.github.com/spec/v1' Components/DevelopmentAssets/Media; then
    echo "Missing Git LFS media" >&2
    exit 1
fi
tools="$PWD/.build/pressgram-tools"
mkdir -p "$tools"
if [[ ! -x "$tools/xcodegen/bin/xcodegen" ]]; then
    curl -fsSL --retry 3 -o "$tools/xcodegen.zip" \
        https://github.com/yonaskolb/XcodeGen/releases/download/2.49.1/xcodegen.zip
    echo "85a9fc411a8d0c1679093b9cd56f6cc4d6b360758eb8a0819cc730e10730f63b  $tools/xcodegen.zip" | shasum -a 256 -c -
    unzip -oq "$tools/xcodegen.zip" -d "$tools"
fi
"$tools/xcodegen/bin/xcodegen" generate
git diff --exit-code --stat HEAD -- ElementX.xcodeproj/project.xcproj \
    ElementX/SupportingFiles/Info.plist ElementX/SupportingFiles/ElementX.entitlements
project=( -project ElementX.xcodeproj -scheme ElementX -derivedDataPath "$PWD/build/DerivedData"
          -onlyUsePackageVersionsFromResolvedFile -jobs 3 )
if [[ ${GITHUB_ACTIONS:-} == true ]]; then
    # The only macro target belongs to this checkout (Components/BuildExtensions).
    project+=( -skipMacroValidation )
fi
if [[ "$mode" == device ]]; then
    xcodebuild "${project[@]}" -configuration Release -destination 'generic/platform=iOS' \
        CODE_SIGNING_ALLOWED=NO build
    app="$PWD/build/DerivedData/Build/Products/Release-iphoneos/ElementX.app"
    python3 ci_scripts/verify_product.py "$app" Release | tee "$out/product.txt"
    echo "Unsigned device build. Not installable or suitable for upload."
    exit 0
fi

device=$(xcrun simctl list --json devices available | python3 -c '
import json, sys
devices = json.load(sys.stdin)["devices"]["com.apple.CoreSimulator.SimRuntime.iOS-27-2"]
print(next(d["udid"] for d in devices if d["name"] == "iPhone 17" and d["isAvailable"]))')
xcrun simctl bootstatus "$device" -b
result="$out/check-$(date +%s).xcresult"
xcodebuild "${project[@]}" -configuration Debug -destination "platform=iOS Simulator,id=$device" \
    -parallel-testing-enabled NO -resultBundlePath "$result" \
    -only-testing:UnitTests/PressgramConfigurationTests -only-testing:UnitTests/AccountProviderTests \
    -only-testing:UnitTests/AppSettingsTests test
xcrun xcresulttool get test-results summary --path "$result" > "$out/tests.json"
python3 - "$out/tests.json" <<'PY'
import json, sys
with open(sys.argv[1]) as f:
    summary = json.load(f)
if summary["passedTests"] < 8 or summary["failedTests"] != 0:
    sys.exit("Missing or failed test cases")
print("Simulator tests passed:", summary["passedTests"])
PY
app="$PWD/build/DerivedData/Build/Products/Debug-iphonesimulator/ElementX.app"
python3 ci_scripts/verify_product.py "$app" Debug | tee "$out/product.txt"
xcrun simctl install "$device" "$app"
launch=$(xcrun simctl launch --terminate-running-process "$device" im.pgram.ios.debug -AppleLanguages '(ru)' -AppleLocale ru_RU)
pid=${launch##*: }
[[ "$pid" =~ ^[0-9]+$ ]]
sleep 5
kill -0 "$pid"
xcrun simctl io "$device" screenshot "$out/start.png"
ditto -c -k --keepParent "$app" "$out/Pressgram-Simulator.zip"
(cd "$out" && shasum -a 256 Pressgram-Simulator.zip > SHA256SUMS)

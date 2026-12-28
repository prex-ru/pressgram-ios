#!/usr/bin/env python3
"""Check project generation and Swift syntax on Linux without using signing keys."""
import json
import plistlib
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = Path("ElementX.xcodeproj/project.xcproj")


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def check_project(work):
    generated = work / "project"
    shutil.copytree(ROOT, generated, ignore=shutil.ignore_patterns(".git", ".build", "build", "DerivedData", "xcuserdata"))
    subprocess.run(["xcodegen", "generate"], cwd=generated, check=True)
    for relative in [PROJECT, *(p.relative_to(ROOT) for pattern in ("*/SupportingFiles/*.entitlements", "*/SupportingFiles/Info.plist")
                                for p in ROOT.glob(pattern))]:
        require((ROOT / relative).read_bytes() == (generated / relative).read_bytes(), f"Regenerate {relative} using XcodeGen")
    raw = (generated / PROJECT).read_text()
    # Xcode 27.2's JSON project format allows trailing commas.
    project = json.loads(re.sub(r",\s*(?=[}\]])", "", raw))
    settings = project["build-settings"]
    require("PressgramConfigurationTests.swift" in raw, "Missing configuration tests")
    require(not settings.get("DEVELOPMENT_TEAM") and "7J4U792NQT" not in raw, "Unexpected team")
    require(settings["APP_GROUP_IDENTIFIER"] == "group.$(BASE_BUNDLE_IDENTIFIER)", "App group mismatch")
    for config, suffix, name in [("Debug", ".debug", "Pressgram Dev"), ("Release", "", "Pressgram")]:
        require(settings[f"BASE_BUNDLE_IDENTIFIER[config={config}]"] == "im.pgram.ios" + suffix, "Bundle ID mismatch")
        require(settings[f"APP_DISPLAY_NAME[config={config}]"] == name, "App display name mismatch")
    for target in ("ElementX", "NSE", "ShareExtension"):
        with (generated / target / "SupportingFiles" / f"{target}.entitlements").open("rb") as f:
            entitlements = plistlib.load(f)
        require(entitlements["com.apple.security.application-groups"] == ["$(APP_GROUP_IDENTIFIER)"], target + " app group")
        require(entitlements["keychain-access-groups"] == ["$(KEYCHAIN_ACCESS_GROUP_IDENTIFIER)"], target + " keychain")
        if target == "ElementX":
            require("webcredentials:pgram.im" in entitlements["com.apple.developer.associated-domains"], "Missing web credentials")
    print("Xcode project, Info.plist files and entitlements verified.", flush=True)


def check_swift(work):
    for target, flag in [("ElementX", "IS_MAIN_APP"), ("NSE", "IS_NSE"),
                         ("ShareExtension", "IS_SHARE_EXTENSION"), ("UnitTests", None)]:
        files = sorted(str(p.relative_to(ROOT)) for p in (ROOT / target / "Sources").rglob("*.swift"))
        if target == "ElementX":
            files.append("Components/Secrets/Secrets.swift")
        require(files, f"No sources: {target}")
        listing = work / (target + ".files")
        listing.write_text("\n".join(files) + "\n")
        for mode in (["Debug"] if target == "UnitTests" else ["Debug", "Release"]):
            triple = "arm64-apple-ios18.5" + ("-simulator" if mode == "Debug" else "")
            args = ["swiftc", "-frontend", "-parse", "-swift-version", "6", "-enable-bare-slash-regex",
                    "-parse-as-library", "-module-name", target, "-target", triple, "-filelist", listing]
            if flag:
                args.extend(["-D", flag])
            if mode == "Debug":
                args.extend(["-D", "DEBUG"])
            subprocess.run(args, cwd=ROOT, check=True)
            print(f"{target} {mode}: parsed {len(files)} files", flush=True)


if __name__ == "__main__":
    require(subprocess.check_output(["xcodegen", "--version"], text=True).strip() == "Version: 2.49.1", "Use XcodeGen 2.49.1")
    with tempfile.TemporaryDirectory(prefix="pressgram-ios-") as tmp:
        check_project(Path(tmp))
        check_swift(Path(tmp))
    print("Syntax only: iOS type checking, linking and runtime tests require the macOS build.")

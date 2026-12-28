#!/usr/bin/env python3
"""Verify the published native libraries for Matrix, calls and rich text without an Apple account."""
import argparse
import hashlib
import json
import os
import plistlib
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "ElementX.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
# Checksums come from Package.swift in the corresponding pinned upstream revisions.
COMPONENTS = {
    "matrix-rust-components-swift": (
        "178508a6f05dba697b008500b82788c464104955", "26.12.17", "MatrixSDKFFI",
        "98476b4273fbaa0f28135c6eabbaf3488f9aa7ed63c6055a3af3baf4789fc097",
    ),
    "matrix-rust-rtc": (
        "b14ae2b8b63a4135306838bf9c8ee7da0bd642e3", "v0.6.1", "MatrixRtcFFI",
        "aea455cc1b760526bf9b44dbf2c610303f425e436da26c14475938d8bebb09a4",
    ),
    "matrix-rich-text-editor-swift": (
        "56077711bf495db926ec3f3efd36ed127fb9ceb1", "2.42.1", "WysiwygComposerFFI",
        "677c6f74ab385b2f63fe46019a353212e59f15de332e5781ad77f386008b8e47",
    ),
}


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def verify(path, digest):
    with path.open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() == digest, f"Checksum mismatch: {path.name}")
    with zipfile.ZipFile(path) as archive:
        properties, = (n for n in archive.namelist() if n.endswith(".xcframework/Info.plist"))
        prefix = properties.removesuffix("Info.plist")
        info = plistlib.loads(archive.read(properties))
        variants = set()
        for lib in info["AvailableLibraries"]:
            if lib["SupportedPlatform"] != "ios" or "arm64" not in lib["SupportedArchitectures"]:
                continue
            binary = prefix + lib["LibraryIdentifier"] + "/" + lib["BinaryPath"]
            require(archive.getinfo(binary).file_size > 0, f"Missing native code: {binary}")
            variants.add(lib.get("SupportedPlatformVariant", "device"))
        require({"device", "simulator"} <= variants, f"Missing iOS arm64 variant: {path.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/pressgram-ios/artifacts")
    args = parser.parse_args()
    pins = {pin["identity"]: pin for pin in json.loads(LOCK.read_text())["pins"]}
    args.cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    for repo, (rev, tag, library, digest) in COMPONENTS.items():
        pin = pins[repo]
        url = "https://github.com/element-hq/" + repo
        require(pin["location"].removesuffix(".git").lower() == url, f"Unexpected origin: {repo}")
        require(pin["state"]["revision"] == rev and pin["state"]["version"] == tag.removeprefix("v"),
                f"Unexpected revision: {repo}")
        path = args.cache / f"{library}-{tag}.xcframework.zip"
        if not path.is_file():
            require(not args.offline, f"Missing archive: {path.name}")
            remote = f"{url}/releases/download/{tag}/{library}.xcframework.zip"
            with tempfile.TemporaryDirectory(dir=args.cache) as tmp:
                part = Path(tmp) / path.name
                with urllib.request.urlopen(remote, timeout=120) as response, part.open("wb") as out:
                    shutil.copyfileobj(response, out)
                verify(part, digest)
                os.replace(part, path)
        else:
            verify(path, digest)
        print(f"{digest}  {path.name}  arm64: device + simulator")


if __name__ == "__main__":
    main()

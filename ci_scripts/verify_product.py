#!/usr/bin/env python3
"""Check the actual application and its two embedded extensions."""
import argparse
import plistlib
from pathlib import Path


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def verify(app, configuration):
    debug = configuration == "Debug"
    base = "im.pgram.ios.debug" if debug else "im.pgram.ios"
    name = "Pressgram Dev" if debug else "Pressgram"
    plugins = app / "PlugIns"
    expected = {
        app: (base, None),
        plugins / "NSE.appex": (base + ".nse", "com.apple.usernotifications.service"),
        plugins / "ShareExtension.appex": (base + ".shareextension", "com.apple.share-services"),
    }
    require(set(plugins.glob("*.appex")) == set(expected) - {app}, "Unexpected extensions")
    main = None
    for path, (identifier, extension) in expected.items():
        with (path / "Info.plist").open("rb") as stream:
            info = plistlib.load(stream)
        for key, value in {
            "CFBundleIdentifier": identifier,
            "CFBundleDisplayName": name,
            "baseBundleIdentifier": base,
            "appGroupIdentifier": "group." + base,
        }.items():
            require(info.get(key) == value, f"{path.name}: incorrect {key}")
        executable = path / info["CFBundleExecutable"]
        require(executable.is_file() and executable.stat().st_size > 0, f"Missing {executable.name}")
        group = info.get("keychainAccessGroupIdentifier", "")
        require(group == base or group.endswith("." + base), "Incorrect keychain group")
        if not extension:
            main = info
            schemes = [s for entry in info["CFBundleURLTypes"] for s in entry["CFBundleURLSchemes"]]
            require(base in schemes, "Missing callback scheme")
            tasks = {base + ".background." + s for s in ("refresh", "search-backfill")}
            require(set(info["BGTaskSchedulerPermittedIdentifiers"]) == tasks, "Incorrect background task identifiers")
            require(not any(k.startswith("classicApp") for k in info), "Unexpected Classic app access")
        else:
            require(info["NSExtension"]["NSExtensionPointIdentifier"] == extension, "Incorrect extension type")
            for key in ("CFBundleVersion", "CFBundleShortVersionString", "keychainAccessGroupIdentifier"):
                require(info[key] == main[key], f"{path.name}: inconsistent {key}")
        print(identifier, info["CFBundleShortVersionString"], info["CFBundleVersion"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("app", type=Path)
    parser.add_argument("configuration", choices=["Debug", "Release"])
    args = parser.parse_args()
    verify(args.app, args.configuration)

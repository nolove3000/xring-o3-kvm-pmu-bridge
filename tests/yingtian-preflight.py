#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Read-only comparison of the 538445360 tablet and a candidate kernel build."""
import argparse
import gzip
from pathlib import Path
import subprocess
import sys

RELEASE = "6.18.21-android17-5-g1d099fcb35e0-abogki538445360-4k"
REQUIRED = ("ARM64", "ARM64_4K_PAGES", "KVM", "ARM_PMUV3", "PERF_EVENTS",
            "MODULES", "MODVERSIONS", "CFI", "KPROBES", "DEBUG_INFO_BTF")


def options(data):
    return {k: v for line in data.splitlines() if line.startswith("CONFIG_")
            for k, v in [line.split("=", 1)]}


def compare(config, tree):
    issues = [key + " missing" for key in REQUIRED if config.get("CONFIG_" + key) != "y"]
    if not tree:
        return issues + ["missing --kdir for matching kernel build output"]
    for name in ("include/config/kernel.release", "include/generated/autoconf.h",
                 ".config", "Module.symvers", "vmlinux"):
        path = tree / name
        if not path.is_file() or path.stat().st_size == 0:
            issues.append("missing " + name)
        elif name.endswith("kernel.release") and path.read_text().strip() != RELEASE:
            issues.append("different kernel release")
        elif name == ".config":
            candidate = options(path.read_text())
            diff = sorted(k for k in config.keys() | candidate.keys()
                          if config.get(k) != candidate.get(k))
            if diff:
                issues.append(f"{len(diff)} config differences, including " + ", ".join(diff[:5]))
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default="adb")
    parser.add_argument("--serial")
    parser.add_argument("--kdir", type=Path)
    args = parser.parse_args()
    adb = [args.adb] + (["-s", args.serial] if args.serial else [])

    def read(*cmd):
        return subprocess.check_output(adb + ["exec-out", *cmd], timeout=15)

    for cmd, expected in [(("getprop", "ro.product.device"), "yingtian"),
                          (("getprop", "ro.soc.model"), "O3"),
                          (("uname", "-r"), RELEASE),
                          (("cat", "/sys/devices/system/cpu/online"), "0-9")]:
        value = read(*cmd).decode().strip()
        print(cmd[-1], value)
        if value != expected:
            return "Device mismatch, expected " + expected
    if not any(line.startswith(b"xring_arm_pmu ") for line in read("cat", "/proc/modules").splitlines()):
        return "No live xring_arm_pmu"
    config = options(gzip.decompress(read("cat", "/proc/config.gz")).decode())
    issues = compare(config, args.kdir)
    for issue in issues:
        print("BLOCKED:", issue)
    print("No load approval: vendor layout, BTF, CRCs, CFI and nVHE still require independent review.")
    return 2 if issues else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, EOFError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))

# Yingtian O3 baseline (2026-12-15)

Upstream 307cc18, Android 17, OS4.0.10.0.XBMCNXM,
Linux 6.18.21-android17-5-g1d099fcb35e0-abogki538445360-4k.
Stock firmware, ten CPUs online, xring_arm_pmu loaded. No bridge loaded.
The earlier upstream validation used a different kernel and a prototype.

Build the two static ARM64 diagnostics from this checkout with
`make -C tests CC=aarch64-linux-gnu-gcc CFLAGS="-O2 -Wall -Wextra -Werror -static"`.
Use the paired device's shell for host diagnostics. The following observations
are independent of any root-only test.

* kvm-pmu-guest-test --cap-only stops before VM creation. Here opening
  /dev/kvm returned EACCES, so KVM_CAP_ARM_PMU_V3 remains unknown.
* perf-guest-filter-probe --cycles uses the generic user cycle event.
  Host readings were 30011556 and 30012322.
* perf-guest-filter-probe --user-filter uses the upstream raw type 11,
  config 0x11, CPU 0 and excludes kernel cycles. Paired counts without/with
  exclude_host were 30001736/30000472 and 30012369/30001000 (exit 3).
  These reproduce the filtering symptom. They do not validate vendor offsets.
* With the companion DroidVM checkout, run
  `python3 ../DroidVM/scripts/o3_avf.py --check --pmu-probe tests/perf-guest-filter-probe`.
  Use only a trusted binary. The guest on the Microdroid kernel exposed
  breakpoint, software and tracepoint. Generic cycles failed with ENOENT.
  ARM64 boot and shutdown succeeded, including a separate plain --check.
  AVF policy and guest kernel configuration may also affect this result.

Run `python3 tests/yingtian-preflight.py --kdir PATH` with a prepared target
build output. The local check stopped before module compilation due to missing
target files. A matching release and config are preliminary checks only.
See BUILD.md for the additional ABI audit. No module install or firmware
change is performed. Neither Windows nor macOS was tested here.

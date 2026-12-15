/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include <sched.h>

static int measure(int generic, int user, int guest, uint64_t *cycles)
{
    struct perf_event_attr a = {
        .type = generic ? PERF_TYPE_HARDWARE : 11,
        .size = sizeof(a),
        .config = generic ? PERF_COUNT_HW_CPU_CYCLES : 0x11,
        .disabled = 1, .exclude_hv = 1, .exclude_host = guest,
        .exclude_kernel = user,
    };
    int fd = syscall(__NR_perf_event_open, &a, 0, -1, -1, 0);
    if (fd < 0) {
        int err = errno;
        fprintf(stderr, "perf_event_open errno=%d (%s)\n", err, strerror(err));
        return err == EPERM || err == EACCES ? 4 : 1;
    }
    int rc = 1;
    if (ioctl(fd, PERF_EVENT_IOC_RESET, 0) || ioctl(fd, PERF_EVENT_IOC_ENABLE, 0)) {
        perror("counter start");
        goto out;
    }
    volatile uint64_t z = 1;
    for (unsigned i = 0; i < 5000000; i++) z = z * 1664525 + 1013904223;
    if (ioctl(fd, PERF_EVENT_IOC_DISABLE, 0)) {
        perror("counter stop");
        goto out;
    }
    ssize_t n = read(fd, cycles, sizeof(*cycles));
    if (n != sizeof(*cycles)) {
        fprintf(stderr, "counter read returned %zd bytes\n", n);
        goto out;
    }
    printf("generic=%d exclude_host=%d cycles=%llu\n", generic, guest,
           (unsigned long long)*cycles);
    rc = 0;
out:
    close(fd);
    return rc;
}

int main(int argc, char **argv)
{
    int generic = argc == 2 && !strcmp(argv[1], "--cycles");
    int user = generic || (argc == 2 && !strcmp(argv[1], "--user-filter"));
    if (argc != 1 && !user) return 64;
    if (!generic) {
        cpu_set_t mask;
        CPU_ZERO(&mask);
        CPU_SET(0, &mask);
        if (sched_setaffinity(0, sizeof(mask), &mask)) {
            perror("affinity");
            return 1;
        }
    }
    uint64_t cycles = 0;
    int rc = measure(generic, user, 0, &cycles);
    if (rc || !cycles) return rc ? rc : 2;
    if (generic) return 0;
    rc = measure(0, user, 1, &cycles);
    return rc ? rc : (cycles ? 3 : 0);
}

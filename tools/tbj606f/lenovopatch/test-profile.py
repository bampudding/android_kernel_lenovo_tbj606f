"""Exercise the P11 post-boot profile without touching live hardware."""
import os
from pathlib import Path
import shlex
import subprocess
import tempfile


script = Path(__file__).with_name("p11-post-boot.sh").read_text()


def fixture(device, little_governor):
    with tempfile.TemporaryDirectory(prefix="p11-profile-") as td:
        root = Path(td)

        def add(path, value):
            node = root / path
            node.parent.mkdir(parents=True, exist_ok=True)
            node.write_text(value + "\n")
            return node

        for name, content in {"getprop": "#!/bin/sh\nprintf '%s\\n' " + shlex.quote(device),
                              "setprop": "#!/bin/sh\n:",
                              "log": "#!/bin/sh\nprintf '%s\\n' \"$*\""}.items():
            (root / name).write_text(content + "\n")
            (root / name).chmod(0o700)

        def policy(i, governor, table, max_freq):
            path = f"sys/devices/system/cpu/cpufreq/policy{i}"
            add(path + "/scaling_governor", governor)
            add(path + "/scaling_available_frequencies", table)
            add(path + "/scaling_max_freq", str(max_freq))
            add(path + "/scaling_min_freq", "500000")
            for k in ("up_rate_limit_us", "down_rate_limit_us", "hispeed_load", "hispeed_freq", "pl"):
                add(path + "/schedutil/" + k, "0")
            return root / path

        little = policy(0, little_governor, "300000 710400 1305600 1804800", 1804800)
        big = policy(4, "schedutil", "1056000 1200000 1401600 2016000", 1200000)
        boost = add("sys/module/cpu_boost/parameters/input_boost_freq", "0:0")
        boost_ms = add("sys/module/cpu_boost/parameters/input_boost_ms", "0")
        add("proc/sys/net/ipv4/tcp_available_congestion_control", "reno bbr")
        bbr = add("proc/sys/net/ipv4/tcp_congestion_control", "reno")
        add("proc/interrupts", "50: 1 2 NVT-ts\n51: 1 2 unrelated")
        irq = add("proc/irq/50/smp_affinity", "01")
        other_irq = add("proc/irq/51/smp_affinity", "02")
        exe = script.replace("root=/\n", "root=" + shlex.quote(td + "/") + "\n", 1)
        assert exe != script
        subprocess.run(["sh", "-e", "-c", exe], env={**os.environ, "PATH": td + ":" + os.environ["PATH"]},
                       check=True, capture_output=True, text=True)

        def expect(path, want):
            assert path.read_text().strip() == str(want), (path.name, path.read_text(), want)

        expect(little / "scaling_governor", little_governor)
        expect(big / "scaling_governor", "schedutil")
        expect(little / "scaling_max_freq", 1804800)
        expect(big / "scaling_max_freq", 1200000)
        expect(other_irq, "02")
        if device != "J606F" or little_governor != "schedutil":
            expect(boost_ms, 0)
        if device != "J606F":
            expect(big / "scaling_min_freq", 500000)
            expect(boost, "0:0")
            expect(irq, "01")
            expect(bbr, "reno")
        else:
            expect(big / "scaling_min_freq", 1056000)
            expect(big / "schedutil/hispeed_freq", 1200000)
            expect(big / "schedutil/hispeed_load", 85)
            expect(big / "schedutil/up_rate_limit_us", 500)
            expect(big / "schedutil/down_rate_limit_us", 15000)
            expect(bbr, "bbr")
            expect(irq, "f0")
            if little_governor == "schedutil":
                expect(little / "scaling_min_freq", 300000)
                expect(little / "schedutil/hispeed_freq", 1305600)
                expect(little / "schedutil/up_rate_limit_us", 1000)
                expect(little / "schedutil/down_rate_limit_us", 20000)
                expect(boost, "0:1305600 4:1200000")
                expect(boost_ms, 400)
            else:
                expect(little / "scaling_min_freq", 500000)
                expect(little / "schedutil/hispeed_freq", 0)
                expect(boost, "0:0")


fixture("J606F", "schedutil")
fixture("J606F", "powersave")
fixture("TB371FC", "schedutil")
print("P11 fixture passed: per-cluster curve, OPP cap, short boost, non-target and alternate governor")

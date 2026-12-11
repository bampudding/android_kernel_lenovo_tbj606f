"""Check a built P11 codec without loading it or performing an audio test."""
import argparse
import collections
from pathlib import Path
import struct
import subprocess
import tempfile


def modinfo(field, module):
    return subprocess.check_output(["modinfo", "-F", field, module], text=True).strip()


def versions(option, module):
    command = subprocess.run(["modprobe", option, module], text=True, capture_output=True)
    if command.returncode and not (option == "--show-exports" and "No data available" in command.stderr):
        raise RuntimeError(command.stderr)
    return {entry[1]: int(entry[0], 16) for line in command.stdout.splitlines()
            if len(entry := line.split()) >= 2 and entry[0].startswith("0x")}


def verify_signature(path, cert):
    magic = b"~Module signature appended~\n"
    data = path.read_bytes()
    if not data.endswith(magic):
        raise ValueError("AW88258 module has no signature trailer")
    end = len(data) - len(magic)
    length = struct.unpack_from(">I", data, end - 4)[0]
    signature_start = end - 12 - length
    if signature_start <= 0 or length == 0 or data[end - 10] != 2:
        raise ValueError("Invalid module PKCS#7 trailer")
    with tempfile.TemporaryDirectory(prefix="p11-amp-signature-") as tmp:
        d = Path(tmp)
        (d / "payload").write_bytes(data[:signature_start])
        (d / "sig").write_bytes(data[signature_start:end - 12])
        subprocess.run(["openssl", "x509", "-inform", "DER", "-in", cert,
                        "-out", d / "cert.pem"], check=True)
        subprocess.run(["openssl", "cms", "-verify", "-binary", "-inform", "DER",
                        "-nointern", "-certfile", d / "cert.pem", "-noverify",
                        "-in", d / "sig", "-content", d / "payload",
                        "-out", "/dev/null"], check=True)


def validate(kout, vendor, amp):
    modules = vendor / "lib/modules"
    old = modules / "audio_aw88258_4pa.ko"
    for f in ("name", "depends"):
        if modinfo(f, amp) != modinfo(f, old):
            raise ValueError(f"Codec module {f} changed")
    if versions("--show-exports", amp) != versions("--show-exports", old):
        raise ValueError("Codec exports changed")
    expected_release = (kout / "include/config/kernel.release").read_text().strip()
    vermagic = modinfo("vermagic", amp).split()
    if not vermagic or vermagic[0] != expected_release or vermagic[1:] != modinfo("vermagic", old).split()[1:]:
        raise ValueError("Unexpected codec vermagic")
    names = (modules / "modules.load").read_text().splitlines()
    if names.index("audio_q6.ko") >= names.index("audio_aw88258_4pa.ko"):
        raise ValueError("Vendor load order does not place Q6 before the codec")

    build_crc = {entry[1]: int(entry[0], 16) for line in (kout / "Module.symvers").read_text().splitlines()
                 if len(entry := line.split()) >= 3}
    inputs = {p.name: (amp if p == old else p) for p in modules.glob("*.ko")}
    if len(inputs) != 31:
        raise ValueError("Unexpected vendor module set")
    exports = collections.defaultdict(dict)
    for name, path in inputs.items():
        for symbol, crc in versions("--show-exports", path).items():
            exports[symbol][name] = crc
    counts = collections.Counter()
    for name, path in inputs.items():
        for symbol, crc in versions("--show-modversions", path).items():
            if symbol in build_crc:
                if build_crc[symbol] != crc:
                    raise ValueError(f"Kernel CRC mismatch in {name}: {symbol}")
            elif not any(other != name and provider_crc == crc
                         for other, provider_crc in exports[symbol].items()):
                raise ValueError(f"Missing matching vendor CRC provider in {name}: {symbol}")
            counts[name] += 1
    assert counts["audio_aw88258_4pa.ko"] == 78, counts["audio_aw88258_4pa.ko"]
    verify_signature(amp, kout / "certs/signing_key.x509")
    print(f"AW88258: authenticated signature for this kernel's build certificate; {counts['audio_aw88258_4pa.ko']} verified imports")
    print(f"Vendor pair: {len(inputs)} modules, {sum(counts.values())} CRC imports, codec identity/load order unchanged")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kout", type=Path)
    p.add_argument("vendor", type=Path)
    p.add_argument("amp", type=Path)
    args = p.parse_args()
    validate(args.kout, args.vendor, args.amp)

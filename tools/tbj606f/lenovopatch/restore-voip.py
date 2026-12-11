"""Restore only the LenovoPatch P11 VoIP route/property contract."""

from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


PORTS = {"voip_rx", "voip_tx"}
FILES = ("etc/audio_policy_configuration.xml", "etc/audio/audio_policy_configuration.xml")
PROP = b"vendor.voice.path.for.pcm.voip"


def split_sources(value):
    return [word.strip() for word in value.split(",") if word.strip()]


def rewrite_policy(original):
    before = ET.fromstring(original, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))

    removed_ports = removed_routes = trimmed_routes = 0
    for module in before.iter("module"):
        for parent in module.findall("mixPorts"):
            for port in list(parent):
                if port.tag == "mixPort" and port.get("name") in PORTS:
                    parent.remove(port)
                    removed_ports += 1
        for parent in module.findall("routes"):
            for route in list(parent):
                if route.tag != "route":
                    continue
                old = split_sources(route.get("sources", ""))
                new = [name for name in old if name not in PORTS]
                if route.get("sink") in PORTS or (old and not new):
                    parent.remove(route)
                    removed_routes += 1
                elif new != old:
                    route.set("sources", ",".join(new))
                    trimmed_routes += 1

    # Preserve the original XML bytes (including OEM comments and formatting)
    # outside the two mixPorts and their specifically affected route tags.
    rx_tx_block = re.compile(
        rb"(?m)^[\t ]*<mixPort\b(?=[^>]*\bname=\"voip_(?:rx|tx)\")[^>]*>"
        rb"[\s\S]*?</mixPort>[\t ]*\n"
    )
    result, num = rx_tx_block.subn(b"", original)
    if num != removed_ports or removed_ports != 2:
        raise ValueError(f"Expected one voip_rx and one voip_tx mixPort; got {num}")

    route_tag = re.compile(rb"(?m)^[\t ]*<route\b[^>]*?/>[\t ]*\n")
    sources_attr = re.compile(rb'\bsources="([^"]*)"')
    sink_attr = re.compile(rb'\bsink="([^"]*)"')
    n_removed, n_trimmed = 0, 0

    def rewrite_route(match):
        nonlocal n_removed, n_trimmed
        text = match.group()
        sink, src = sink_attr.search(text), sources_attr.search(text)
        if not sink or not src:
            return text
        old = split_sources(src.group(1).decode())
        new = [name for name in old if name not in PORTS]
        if sink.group(1).decode() in PORTS or (old and not new):
            n_removed += 1
            return b""
        if new != old:
            n_trimmed += 1
            a, b = src.span(1)
            return text[:a] + ",".join(new).encode() + text[b:]
        return text

    result = route_tag.sub(rewrite_route, result)
    if (n_removed, n_trimmed) != (removed_routes, trimmed_routes) or not n_removed or not n_trimmed:
        raise ValueError("VoIP route mutation does not match XML policy")

    after = ET.fromstring(result, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))

    def semantic(e):
        return e.tag, sorted(e.attrib.items()), (e.text or "").strip(), [semantic(c) for c in e]

    if semantic(before) != semantic(after):
        raise ValueError("An unrelated audio policy element changed")
    if re.search(rb"\bvoip_(?:rx|tx)\b", result, re.I):
        raise ValueError("Dedicated VoIP route reference remains")
    if not any(x.get("name") == "primary output" for x in after.iter("mixPort")):
        raise ValueError("Primary output did not survive the policy edit")
    return result, (num, n_removed, n_trimmed)


def restore(root):
    updated = {}
    for file in FILES:
        path = root / file
        data, counts = rewrite_policy(path.read_bytes())
        updated[path] = data
        print(f"{file}: removed {counts[0]} mixPorts and {counts[1]} dedicated routes; adjusted {counts[2]} routes")
    p = root / "build.prop"
    before = p.read_bytes()
    if len(re.findall(rb"(?m)^" + re.escape(PROP) + rb"=", before)) != 1:
        raise ValueError("Expected a single HAL PCM VoIP property")
    after, count = re.subn(rb"(?m)^" + re.escape(PROP) + rb"=true$", PROP + b"=false", before)
    if count != 1:
        raise ValueError("Unexpected HAL PCM VoIP default")
    updated[p] = after
    for path, data in updated.items():
        path.write_bytes(data)
    print(f"{PROP.decode()}=false; compressed-VoIP setting and ordinary routes untouched")


if __name__ == "__main__":
    restore(Path(sys.argv[1]))

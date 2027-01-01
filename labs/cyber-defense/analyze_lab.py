#!/usr/bin/env python3
"""Summarize synthetic, normalized defensive alerts and offline network CSVs.

No network access, live collection or scanning. The output is a lab artifact,
not an incident finding. Never commit sensitive real-world data.
"""
import argparse
import csv
import hashlib
import ipaddress
import json
from collections import Counter
from pathlib import Path

MAX_BYTES = 8 * 1024 * 1024
SEVERITIES = {"low", "medium", "high", "critical"}

def checked_bytes(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"input exceeds lab limit: {path}")
    return data

def alert_summary(path):
    raw = checked_bytes(path)
    rule_counts, severity_counts, unique = Counter(), Counter(), set()
    for i, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        event = json.loads(line)
        if not isinstance(event, dict):
            raise ValueError(f"row {i}: expected object")
        identity, rule, severity = (event.get(k) for k in ("id", "rule", "severity"))
        if not isinstance(identity, str) or not identity.strip() or not isinstance(rule, str) or not rule.strip() or not isinstance(severity, str) or severity not in SEVERITIES:
            raise ValueError(f"row {i}: invalid ID, rule or severity")
        if identity in unique:
            raise ValueError(f"row {i}: duplicate alert ID")
        unique.add(identity)
        rule_counts[rule] += 1
        severity_counts[severity] += 1
    return {"scope": "offline lab; counts are not proof of compromise",
            "input_sha256": hashlib.sha256(raw).hexdigest(),
            "alert_count": len(unique), "rules": dict(sorted(rule_counts.items())),
            "severities": dict(sorted(severity_counts.items()))}

def network_summary(path):
    raw = checked_bytes(path)
    import io
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    required = {"frame", "src", "dst", "protocol", "bytes"}
    if reader.fieldnames is None or not required.issubset(reader.fieldnames):
        raise ValueError("CSV needs frame,src,dst,protocol,bytes")
    protocols, destinations, frames = Counter(), Counter(), set()
    total_bytes = 0
    for row in reader:
        frame, size = int(row["frame"]), int(row["bytes"])
        if frame <= 0 or frame in frames or size < 0:
            raise ValueError("invalid/duplicate frame or negative byte count")
        frames.add(frame)
        ipaddress.ip_address(row["src"])
        dst = str(ipaddress.ip_address(row["dst"]))
        proto = row["protocol"].strip().upper()
        if not proto:
            raise ValueError("empty protocol")
        protocols[proto] += 1
        destinations[dst] += 1
        total_bytes += size
    return {"scope": "offline lab; observed metadata only",
            "input_sha256": hashlib.sha256(raw).hexdigest(),
            "frame_count": len(frames), "total_bytes": total_bytes,
            "protocols": dict(sorted(protocols.items())),
            "destinations": dict(sorted(destinations.items()))}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["alerts", "network"])
    parser.add_argument("input", type=Path)
    opts = parser.parse_args()
    try:
        result = alert_summary(opts.input) if opts.mode == "alerts" else network_summary(opts.input)
    except (ValueError, OSError, TypeError, KeyError) as exc:
        parser.exit(2, f"invalid lab input: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()

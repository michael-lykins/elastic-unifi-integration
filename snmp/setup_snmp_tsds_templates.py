#!/usr/bin/env python3
"""
setup_snmp_tsds_templates.py — create TSDS-mode (index.mode: time_series) index
templates for the SNMP entity types that are actual metrics: device, interface,
vap, radio.

mac_entry and lldp_neighbor are intentionally NOT covered here -- they're
inventory/topology snapshots (MAC table membership, LLDP adjacency), not gauge/
counter measurements, and stay on the existing plain "unifi.snmp" dataset.

Each template creates its own data stream (metrics-unifi.snmp.<type>-default),
matching the ECS/Fleet <integration>.<metricset> dataset convention already
used elsewhere in this cluster (e.g. metrics-system.process.summary-default).

Usage:
    python setup_snmp_tsds_templates.py            # create/update all 4
    python setup_snmp_tsds_templates.py device      # just one
"""

import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

ES_URL = os.getenv("ELASTICSEARCH_URL", "").rstrip("/")
ES_KEY = os.getenv("ELASTICSEARCH_API_KEY", "")

if not ES_URL or not ES_KEY:
    print("ELASTICSEARCH_URL and ELASTICSEARCH_API_KEY must be set (see .env)")
    sys.exit(1)

HEADERS = {
    "Authorization": f"ApiKey {ES_KEY}",
    "Content-Type": "application/json",
}


def dim(type_="keyword"):
    return {"type": type_, "time_series_dimension": True}


def gauge(type_="double"):
    return {"type": type_, "time_series_metric": "gauge"}


def counter(type_="long"):
    return {"type": type_, "time_series_metric": "counter"}


def kw():
    return {"type": "keyword", "ignore_above": 1024}


# ─── Field mappings per entity type ───────────────────────────────────────────
# Common to every stream: @timestamp, host.name (dimension), service.name,
# event.dataset, snmp.entity_type, @version.

COMMON_PROPS = {
    "@timestamp":        {"type": "date"},
    "@version":          kw(),
    "host.name":         dim(),
    "service.name":      kw(),
    "event.dataset":     kw(),
    "snmp.entity_type":  kw(),
}

DEVICE_PROPS = {
    **COMMON_PROPS,
    "device.contact":            kw(),
    "device.cpu_avg_pct":        gauge("float"),
    "device.firmware":           kw(),
    "device.hw_descr":           kw(),
    "device.ip":                 {"type": "ip"},
    "device.load_1m":            gauge("float"),
    "device.load_5m":            gauge("float"),
    "device.load_15m":           gauge("float"),
    "device.location":           kw(),
    "device.memory_total_bytes": gauge("long"),
    "device.memory_used_bytes":  gauge("long"),
    "device.memory_used_pct":    gauge("float"),
    "device.model":              kw(),
    "device.name":                kw(),
    "device.serial":              kw(),
    "device.sys_descr":           kw(),
    "device.sys_object_id":       kw(),
    "device.type":                kw(),
    "device.uptime_sec":          gauge("long"),
    "icmp.in_dest_unreachs":          counter(),
    "icmp.in_dest_unreachs_per_sec":  gauge("float"),
    "icmp.in_errors":                 counter(),
    "icmp.in_errors_per_sec":         gauge("float"),
    "icmp.in_msgs":                   counter(),
    "icmp.in_msgs_per_sec":           gauge("float"),
    "icmp.out_dest_unreachs":         counter(),
    "icmp.out_dest_unreachs_per_sec": gauge("float"),
    "icmp.out_msgs":                  counter(),
    "icmp.out_msgs_per_sec":          gauge("float"),
    "ip.in_delivers":            counter(),
    "ip.in_delivers_per_sec":    gauge("float"),
    "ip.in_receives":            counter(),
    "ip.in_receives_per_sec":    gauge("float"),
    "ip.out_requests":           counter(),
    "ip.out_requests_per_sec":   gauge("float"),
    "tcp.curr_estab":            gauge("long"),
    "tcp.in_segs":               counter(),
    "tcp.in_segs_per_sec":       gauge("float"),
    "tcp.out_segs":              counter(),
    "tcp.out_segs_per_sec":      gauge("float"),
    "udp.in_datagrams":          counter(),
    "udp.in_datagrams_per_sec":  gauge("float"),
    "udp.out_datagrams":         counter(),
    "udp.out_datagrams_per_sec": gauge("float"),
}

INTERFACE_PROPS = {
    **COMMON_PROPS,
    "device.ip":              {"type": "ip"},
    "device.name":            kw(),
    "device.model":           kw(),
    "device.type":            kw(),
    "device.uptime_sec":      gauge("long"),
    "interface.index":        {"type": "long"},
    "interface.if_name":      kw(),
    "interface.name":         dim(),
    "interface.descr":        kw(),
    "interface.type":         {"type": "long"},
    "interface.admin_status": kw(),
    "interface.status":       kw(),
    "interface.role":         kw(),
    "interface.connector_present": {"type": "boolean"},
    "interface.speed_mbps":         {"type": "long"},
    "interface.utilization_pct":    gauge("float"),
    "interface.rx_bytes":           counter(),
    "interface.tx_bytes":           counter(),
    "interface.rx_pkts":            counter(),
    "interface.tx_pkts":            counter(),
    "interface.rx_errors":          counter(),
    "interface.tx_errors":          counter(),
    "interface.rx_discards":        counter(),
    "interface.tx_discards":        counter(),
    "interface.rx_bcast_pkts":      counter(),
    "interface.tx_bcast_pkts":      counter(),
    "interface.rx_mcast_pkts":      counter(),
    "interface.tx_mcast_pkts":      counter(),
    "interface.align_errors":       counter(),
    "interface.fcs_errors":         counter(),
    "interface.frame_too_long":     counter(),
    "interface.rx_bytes_per_sec":   gauge("float"),
    "interface.tx_bytes_per_sec":   gauge("float"),
    "interface.rx_errors_per_sec":  gauge("float"),
    "interface.tx_errors_per_sec":  gauge("float"),
}

VAP_PROPS = {
    **COMMON_PROPS,
    "device.ip":         {"type": "ip"},
    "device.name":       kw(),
    "device.model":      kw(),
    "device.type":       kw(),
    "device.uptime_sec": gauge("long"),
    "vap.index":         {"type": "long"},
    "vap.name":          dim(),
    "vap.ssid":          kw(),
    "vap.bssid":         kw(),
    "vap.channel":       {"type": "long"},
    "vap.radio_band":    kw(),
    "vap.usage":         kw(),
    "vap.up":            {"type": "boolean"},
    "vap.num_stations":       gauge("long"),
    "vap.tx_power_dbm":       gauge("long"),
    "vap.tx_packets":         counter(),
    "vap.rx_packets":         counter(),
    "vap.tx_bytes":           counter(),
    "vap.rx_bytes":           counter(),
    "vap.tx_retries":         counter(),
    "vap.rx_bytes_per_sec":   gauge("float"),
    "vap.tx_bytes_per_sec":   gauge("float"),
}

RADIO_PROPS = {
    **COMMON_PROPS,
    "device.ip":         {"type": "ip"},
    "device.name":       kw(),
    "device.model":      kw(),
    "device.type":       kw(),
    "device.uptime_sec": gauge("long"),
    "radio.index":       {"type": "long"},
    "radio.name":        dim(),
    "radio.band":        kw(),
    "radio.cu_self_tx_pct":   gauge("long"),
    "radio.cu_self_rx_pct":   gauge("long"),
    "radio.cu_total_pct":     gauge("long"),
    "radio.cu_other_bss_pct": gauge("long"),
    "radio.tx_packets":       counter(),
    "radio.rx_packets":       counter(),
}

ENTITY_TYPES = {
    "device":    DEVICE_PROPS,
    "interface": INTERFACE_PROPS,
    "vap":       VAP_PROPS,
    "radio":     RADIO_PROPS,
}


def flat_to_nested(flat_props):
    """Turn {'device.ip': {...}} into nested {'device': {'properties': {'ip': {...}}}}."""
    nested = {}
    for dotted, mapping in flat_props.items():
        parts = dotted.split(".")
        cursor = nested
        for part in parts[:-1]:
            cursor = cursor.setdefault(part, {"properties": {}})["properties"]
        cursor[parts[-1]] = mapping
    return nested


def build_template(entity_type, props):
    dataset = f"unifi.snmp.{entity_type}"
    return {
        "index_patterns": [f"metrics-{dataset}-*"],
        "data_stream": {},
        "priority": 300,
        "template": {
            "settings": {
                # number_of_shards/number_of_replicas are not settable on serverless
                # (autoscaled) -- only index.mode is ours to configure here.
                "index": {
                    "mode": "time_series",
                }
            },
            "mappings": {
                "properties": flat_to_nested(props)
            },
        },
        "_meta": {
            "description": f"TSDS template for UniFi SNMP {entity_type} metrics (pilot conversion)",
            "managed_by": "setup_snmp_tsds_templates.py",
        },
    }


def put_template(entity_type, props):
    name = f"metrics-unifi.snmp.{entity_type}"
    body = build_template(entity_type, props)
    resp = requests.put(
        f"{ES_URL}/_index_template/{name}",
        headers=HEADERS,
        json=body,
        timeout=30,
    )
    if resp.status_code >= 300:
        print(f"FAILED {name}: {resp.status_code} {resp.text}")
        return False
    print(f"OK  {name}  (dataset unifi.snmp.{entity_type}, {len(props)} fields)")
    return True


def main():
    args = sys.argv[1:]
    targets = args if args else list(ENTITY_TYPES.keys())

    ok = True
    for t in targets:
        if t not in ENTITY_TYPES:
            print(f"Unknown entity type '{t}'. Choose from: {', '.join(ENTITY_TYPES)}")
            sys.exit(1)
        ok = put_template(t, ENTITY_TYPES[t]) and ok

    if not ok:
        sys.exit(1)

    print("\nTemplates are live. Data streams will be created automatically the")
    print("first time Logstash writes a document with the matching dataset -- no")
    print("further action needed here until the Logstash pipelines are deployed.")


if __name__ == "__main__":
    main()

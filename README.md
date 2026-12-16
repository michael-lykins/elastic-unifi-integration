# Elastic UniFi Integration

Elastic Agent (Fleet) integration for Ubiquiti UniFi networks, tested on a UDM-Pro
with U6 access points and a USW Pro 24 PoE switch.

Two parts:

| Part | Collects | How |
|---|---|---|
| **Fleet package** (repo root) | Devices, clients, DPI, network health, rogue APs, speed tests, firewall policies, WLAN and network config, controller settings, UniFi Protect inventory, syslog, netconsole | Elastic Agent, UniFi Network API (CEL) + UDP syslog |
| **[`snmp/`](snmp/README.md)** | Interface counters, per-radio and per-SSID stats, switch MAC table, LLDP topology | Logstash, SNMPv3 |

The package installs 11 dashboards. **WiFi Health, Gateway & Switch Health, Topology,
Overview and Posture** use SNMP data for some or all panels, so set up
[`snmp/`](snmp/README.md) too if you want those filled in.

## Quick start

1. Build and upload the package:
   ```bash
   elastic-package build
   # Upload build/packages/unifi-<version>.zip in Kibana → Integrations → Upload integration
   ```
2. Add the **UniFi** integration to an agent policy. Give it your UniFi console URL
   (for example `https://192.168.1.1`) and a UniFi OS API key
   (Settings → Admins & Users → API Keys).
3. Point UniFi remote syslog at the agent host, port 5514 by default.
4. For the SNMP dashboards, follow [`snmp/README.md`](snmp/README.md).

Package details: [docs/README.md](docs/README.md). Version history: [changelog.yml](changelog.yml).

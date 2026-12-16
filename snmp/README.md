# UniFi SNMP collection (Logstash)

The Fleet package collects everything it can from the UniFi Network API. Interface
counters, per-radio and per-SSID stats, the switch MAC table and LLDP topology only
come from SNMP, so they are collected by these Logstash pipelines instead.

**Without these pipelines, the dashboards below have empty SNMP panels:**

| Dashboard | Needs SNMP for |
|---|---|
| UniFi WiFi Health | Per-radio channel, utilization, retries; per-SSID (VAP) stats |
| UniFi Gateway & Switch Health | Interface throughput, errors, discards, utilization |
| UniFi Topology | LLDP neighbors, switch MAC-forwarding table |
| UniFi Overview | Interface and radio summary cards |
| UniFi Posture | SNMP panels (the API-based posture checks work without it) |

## What's here

| File | Polls | Writes to |
|---|---|---|
| `unifi-snmp-gateway.conf` | UDM-Pro / gateway | `metrics-unifi.snmp.device-default`, `metrics-unifi.snmp.interface-default`, `metrics-unifi.snmp-default` |
| `unifi-snmp-ap.conf` | Access points (U6 tested) | `metrics-unifi.snmp.device-default`, `metrics-unifi.snmp.radio-default`, `metrics-unifi.snmp.vap-default`, `metrics-unifi.snmp.interface-default`, `metrics-unifi.snmp-default` |
| `unifi-snmp-switch.conf` | Managed switch (USW Pro 24 PoE tested) | `metrics-unifi.snmp.device-default`, `metrics-unifi.snmp.interface-default`, `metrics-unifi.snmp-default` (MAC table, LLDP) |
| `setup_snmp_tsds_templates.py` | Run once | Creates the time series (TSDS) index templates for the `device`, `interface`, `radio` and `vap` streams |

## Setup

### 1. Enable SNMPv3 in UniFi

In UniFi Network settings, open **SNMP Monitoring** (search "SNMP" in Settings; its
location moves between controller versions). Enable **SNMPv3** and set a username
and password. Apply to the site so the gateway, APs and switches all
pick it up. The pipelines use `authPriv` with SHA and AES. If your controller only
lets you set one password, use it for both `SNMP_V3_AUTH_PASS` and `SNMP_V3_PRIV_PASS`.

The Logstash host needs UDP 161 access to each device.

### 2. Create the index templates (once)

```bash
pip install requests python-dotenv
export ELASTICSEARCH_URL=https://<your-deployment>.es.<region>.cloud.es.io
export ELASTICSEARCH_API_KEY=<api key with manage_index_templates>
python setup_snmp_tsds_templates.py
```

Run this **before** starting the pipelines. Otherwise the first documents create
plain data streams instead of TSDS ones, and you'll need to delete them and start over.

### 3. Set the Logstash environment

Add these to the Logstash keystore (`bin/logstash-keystore add NAME`) or
`/etc/default/logstash`:

```bash
# Elasticsearch
ES_HOSTS=https://<your-deployment>.es.<region>.cloud.es.io:443
ES_API_KEY=<id:key>                # needs create_doc on metrics-unifi.snmp*

# SNMPv3
SNMP_V3_USER=logstash
SNMP_V3_AUTH_PASS=<password>
SNMP_V3_PRIV_PASS=<password>

# Devices
UNIFI_GATEWAY_HOST=192.168.1.1
UNIFI_SWITCH_HOST=192.168.1.20
UNIFI_AP_HOST_1=192.168.1.30
UNIFI_AP_HOST_2=192.168.1.31
UNIFI_AP_HOST_3=192.168.1.32

# Optional: friendly names (otherwise the device sysName is used)
UNIFI_SNMP_DEVICE_NAMES=192.168.1.30=Office AP,192.168.1.31=Upstairs AP
```

Logstash won't start a pipeline that references an unset variable. If you have
fewer than three APs, delete the extra `{ host => ... }` lines in
`unifi-snmp-ap.conf`. If you have more, add lines with `UNIFI_AP_HOST_4` and so on.
If you have no managed switch, skip `unifi-snmp-switch.conf`.

### 4. Run the pipelines

Either copy the `.conf` files into Logstash's `pipelines.yml`, or paste each one
into Kibana → Stack Management → Logstash Pipelines (centralized management).

```yaml
# pipelines.yml
- pipeline.id: unifi-snmp-gateway
  path.config: /etc/logstash/conf.d/unifi-snmp-gateway.conf
- pipeline.id: unifi-snmp-ap
  path.config: /etc/logstash/conf.d/unifi-snmp-ap.conf
- pipeline.id: unifi-snmp-switch
  path.config: /etc/logstash/conf.d/unifi-snmp-switch.conf
```

### 5. Check the data

In Discover or ES|QL:

```
FROM metrics-unifi.snmp* | STATS count = COUNT(*) BY data_stream.dataset, device.name
```

Data shows up within a couple of minutes. Rates (`*_per_sec`) need two polls, so
those panels fill in after about two minutes.

## Notes

- The UDM-Pro does not implement HOST-RESOURCES-MIB or ENTITY-MIB, so gateway CPU,
  memory and temperature come from the Fleet `unifi.device` stream, not SNMP.
- The USW Flex Mini's SNMP agent doesn't respond on v3 or v2c, so it isn't polled.

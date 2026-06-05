# IoT and OT Extension

APEX Range can connect to IoT and OT teaching by extending the same graph model, not by adding unsafe real-world exploitation.

## Teaching Mapping

IoT and OT systems add asset classes that make attack graph reasoning more valuable:

- IoT gateway
- Sensor
- Actuator
- Firmware update service
- Device cloud control plane
- Engineering workstation
- HMI
- Historian
- Jump host
- PLC simulator
- Safety system

## Graph Model

Useful node types:

- `iot_device`
- `firmware`
- `gateway`
- `sensor`
- `actuator`
- `engineering_workstation`
- `hmi`
- `historian`
- `plc_simulator`
- `safety_system`

Useful edge types:

- `can_bridge_zone`
- `can_update_firmware`
- `can_read_telemetry`
- `can_send_command`
- `can_change_setpoint`
- `can_access_historian`
- `can_reach_safety_boundary`
- `mitigated_by`

## Safe Lab Pattern

Use simulated services and protocol-shaped telemetry. Do not attack real controllers. Do not ship destructive payloads. Model the learning goal through safe proof endpoints, deterministic logs, and graph controls.

## Example Attack Graph Lesson

An IoT or OT profile could teach:

1. Exposed device-management API reaches an IoT gateway.
2. Gateway has stale firmware metadata.
3. Firmware update token can reach a device group.
4. Device telemetry trust reaches a historian.
5. Historian trust reaches an engineering workstation.
6. Engineering workstation can issue a simulated setpoint change proof.

The student outcome is not a destructive action. The outcome is an evidence-backed explanation of trust sprawl, weak firmware governance, telemetry blind spots, and control choices.

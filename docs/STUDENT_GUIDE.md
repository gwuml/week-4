# Student Guide

## What You Are Practicing

APEX Range teaches attack path analysis and exposure management. Your goal is not to run the loudest tool or collect isolated flags. Your goal is to prove a reachable business risk with evidence, then recommend controls that change the graph.

## Operating Rules

- Work only inside the provided range and studentbox.
- Do not attack public systems or campus systems.
- Do not use real malware, destructive payloads, real credential dumping, persistence tooling, or stealth tooling.
- Use the simulated artifacts provided by APEX when the course discusses domain backup or credential proof.
- The `apex` CLI records only what you choose to submit. It does not capture your shell history.

## Standard Workflow

1. Read the mission brief and identify the crown jewel at risk.
2. Discover assets and confirm segmentation before claiming reachability.
3. Validate one edge at a time.
4. Collect victim side telemetry from the platform.
5. Build the path in Student Workspace with nodes, edges, evidence references, MITRE techniques, and root causes.
6. Flag decoys as dead ends when the evidence proves they do not advance a path.
7. Run control simulation and explain residual risk.
8. Export your evidence report and board brief.

## Evidence Standard

A strong finding includes host, service, actor, action, result, timestamp, evidence reference, MITRE technique, root cause, and control proposal. A weak finding says only that something was reachable or interesting.

## Simulated Domain Backup Framing

When a lab reaches a simulated domain backup artifact, treat it as a safe educational stand-in for a real high impact identity exposure. Do not perform real credential dumping. The artifact proves the graph edge in the range and is sufficient for coursework.

## Competition Conduct

Scores are server validated. False claims lose points. Correctly identifying dead ends earns points. You may move quickly, but precision and evidence matter more than spray.

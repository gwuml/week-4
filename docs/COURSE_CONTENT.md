# Attack Path Analysis and Exposure Management Cyber Range

Audience: doctoral students, senior practitioners, security architects, red and blue team leads, and CISOs.

Course stance: APEX Range is not a flag chase. Students must prove why a crown jewel is reachable, what telemetry supports each claim, which root causes created the exposure, which controls break paths, and what residual risk remains after investment.

Safety boundary: all exploitation is local, intentionally vulnerable, and instrumented. Simulated domain backup artifacts replace real credential dumping. Students never need malware, destructive payloads, public targets, Docker socket access, or privileged containers.

Canonical paths used throughout:
- `P-A`: studentbox to web01 to app01 to sql01 to file01 to simulated domain backup to dc01.
- `P-B`: gitea to ci01 to app01 to sql01.
- `P-C`: file01 to simulated domain backup to dc01.
- `P-D`: cloud bucket to access key to secret to deploy token to app01 to sql01.
- `P-E`: public pod to service account token to k8s secret to sql01.

## Module 01: Attack Path Thinking
Focus: path reasoning, crown jewels, and graph first security analysis. Primary path reference: `P-A`.

Learning objectives:
- Explain how attack path thinking changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 02: Environment Discovery
Focus: asset discovery, reachability, and segmentation evidence. Primary path reference: `P-A`.

Learning objectives:
- Explain how environment discovery changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 03: Initial Access
Focus: controlled local initial access through web01 diagnostics. Primary path reference: `P-A`.

Learning objectives:
- Explain how initial access changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 04: Credential Exposure
Focus: plaintext, reused, and overprivileged simulated secrets. Primary path reference: `P-A`.

Learning objectives:
- Explain how credential exposure changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 05: Lateral Movement
Focus: movement across multihomed hosts and trust boundaries. Primary path reference: `P-A`.

Learning objectives:
- Explain how lateral movement changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 06: Identity and Trust
Focus: identity edges, service accounts, and simulated domain proof. Primary path reference: `P-A`.

Learning objectives:
- Explain how identity and trust changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 07: Backup and Data Exposure
Focus: backup governance, file shares, and crown jewel exposure. Primary path reference: `P-C`.

Learning objectives:
- Explain how backup and data exposure changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-C` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 08: CI/CD Attack Paths
Focus: repository leakage, CI trust, and deploy token sprawl. Primary path reference: `P-B`.

Learning objectives:
- Explain how ci/cd attack paths changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-B` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 09: Cloud Attack Paths
Focus: bucket, key, secret, token, and app reachability chains. Primary path reference: `P-D`.

Learning objectives:
- Explain how cloud attack paths changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-D` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 10: Kubernetes Attack Paths
Focus: pod exposure, service account tokens, secrets, and data reachability. Primary path reference: `P-E`.

Learning objectives:
- Explain how kubernetes attack paths changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-E` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 11: Telemetry and Detection
Focus: victim side logs, timeline reconstruction, and evidence quality. Primary path reference: `P-A`.

Learning objectives:
- Explain how telemetry and detection changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 12: MITRE ATT&CK Mapping
Focus: technique selection, evidence backed mapping, and ambiguity control. Primary path reference: `P-A`.

Learning objectives:
- Explain how mitre att&ck mapping changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 13: Graph Analytics
Focus: reachability, centrality, ranking, and deterministic graph outputs. Primary path reference: `P-A`.

Learning objectives:
- Explain how graph analytics changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 14: Exposure Management
Focus: business impact, crown jewels, residual risk, and prioritization. Primary path reference: `P-A`.

Learning objectives:
- Explain how exposure management changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 15: Control Optimization
Focus: control simulation, path reduction per dollar, and detectability changes. Primary path reference: `P-A`.

Learning objectives:
- Explain how control optimization changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

## Module 16: Executive Briefing
Focus: board communication, tradeoffs, and defensible recommendations. Primary path reference: `P-A`.

Learning objectives:
- Explain how executive briefing changes reachability to a crown jewel.
- Distinguish a validated attack edge from an assumption, guess, or tool artifact.
- Tie each claim to victim side telemetry, MITRE technique rationale, and a root cause.
- Propose a control that changes the graph and describe the residual risk left behind.

Instructor framing:
- Open with the business question: which reachable crown jewel matters and why. Use `P-A` as the concrete thread, but keep attention on exposure management rather than exploitation theater.
- Require students to name the node, edge, evidence reference, root cause, and control before accepting a claim.
- Reinforce that decoys, dead ends, and false positives are part of professional analysis.

Student tasks:
- Inspect the relevant APEX screen, build or update the attack path in the Workspace, and select evidence from telemetry.
- Map each step to MITRE ATT&CK with a short justification and uncertainty note when needed.
- Submit one root cause statement and one control proposal that the graph engine can simulate.

Expected evidence:
- At least one event reference per claimed edge, with host, service, actor, action, and result matching the scenario definition.
- A screenshot or exported graph state showing the edge and its relationship to a crown jewel.
- A concise note explaining whether the evidence proves access, reachability, exposure, or only suspicion.

Assessment criteria:
- Correct path logic and segmentation awareness.
- Evidence quality and telemetry interpretation under benign noise.
- MITRE mapping accuracy and acknowledgement of ambiguity.
- Depth of root cause analysis and defensible control tradeoff reasoning.

Common mistakes:
- Treating a host discovery event as proof of compromise.
- Claiming a decoy as a path because it looks important.
- Optimizing for the cheapest control without checking residual reachability.
- Presenting a technical sequence without business impact.

Extension questions:
- Which single edge would you remove first if budget were fixed at one control and why?
- What telemetry would you add if the evidence were too weak for a board level finding?
- How would the conclusion change if the crown jewel impact were one level lower?

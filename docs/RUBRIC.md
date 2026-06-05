# APEX Range Rubric

Total suggested grade: 100 points. Competition points may contribute up to 10 percent when the instructor enables that policy in `competition/rules.yml`.

| Criterion | Points | Excellent | Adequate | Needs Work |
|---|---:|---|---|---|
| Validated attack path logic | 15 | Multiple viable paths or a complete assigned path with correct edges and no unsupported leaps | Mostly correct path with minor edge ambiguity | Claims access without proving edge semantics |
| Evidence and telemetry | 15 | Every step cites matching victim side evidence and explains signal amid noise | Most steps cite evidence, some interpretation gaps | Evidence is missing, irrelevant, or tool centered |
| MITRE ATT&CK mapping | 10 | Techniques are accurate, justified, and acknowledge ambiguity | Techniques are plausible but lightly justified | Techniques are absent or guessed |
| Root cause depth | 15 | Explains system, identity, process, and governance causes | Identifies direct technical cause | Lists symptoms only |
| Decoy and dead end handling | 10 | Correctly flags decoys and avoids false paths | Avoids most false paths | Claims decoys as valid exposure |
| Control simulation and tradeoffs | 15 | Controls break paths, budget logic is clear, residual risk is quantified | Controls are reasonable but tradeoffs are thin | Controls are generic or not simulated |
| Executive brief | 10 | Clear board level story with business impact and prioritized action | Understandable but too technical or incomplete | Fragmented and not decision ready |
| Board defense | 10 | Handles challenge questions with evidence and calm reasoning | Answers most questions but misses some depth | Cannot defend assumptions or numbers |

## Auto Gradable Items

The platform can grade path correctness, evidence reference validity, MITRE mapping against accepted sets, root cause tagging, decoy identification, control breakage, residual risk tolerance, and competition score events.

## Instructor Judged Items

The instructor grades argument quality, executive judgment, communication, and board response. The platform must present artifacts, not pretend to judge doctoral reasoning deterministically.

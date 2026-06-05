# APEX Path Hunt Competition

## Purpose

APEX Path Hunt turns exposure management into a team sport. Teams compete to discover, validate, and defend attack paths while the Arena builds a live global exposure graph.

## Formats

### Open Path Hunt

Every team races to discover as many distinct viable paths as possible, including correct decoy classification. Use Mode C Pattern B so each team gets an isolated replica with a team variant seed.

### Assigned Paths

Each team owns a persona and path family, such as external, developer, insider, cloud, or k8s. The team must produce the deepest evidence backed analysis and defend it to the board. Use Pattern A for lighter classroom operation or Pattern B for stronger isolation.

## Scoring Summary

Teams earn points for validated full paths, validated steps, correct telemetry references, correct MITRE techniques, decoy identification, control proposals that break paths, residual risk calculations, and first to find discoveries. Teams lose points for false claims.

## Arena

The Arena shows a live leaderboard, global attack graph, crown jewel shields, MITRE coverage heatmap, latest validated path ticker, and countdown timer. Score events stream from the server and are never self reported.

## The Convergence

At the end, `make converge` unions all team validated subgraphs into the complete enterprise exposure graph. The instructor uses the merged graph to ask which control removes the most paths and which control gives the best path reduction per dollar.

## Fairness

Variant seeds change secrets and flags while keeping path structure identical. Mode X disables solution and hint endpoints and excludes instructor material from the student package. Precision matters more than speed.

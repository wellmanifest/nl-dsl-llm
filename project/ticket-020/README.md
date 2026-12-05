# Ticket 020: Add A2A agent and URI Bus surfaces to unified interface parity with secret-safe bus logging

- **ID**: ticket-020
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-05

## Goal and scope

Owner request 2026-12-05: Heyasa projects (heyasa, subactor, tellmesh, oqllm) must integrate
at every level without duplicating logic. Interface parity named CLI, REST, MCP, gRPC and
WebSocket, but not A2A agents or the URI Bus, so services reached by agents and by
`proc://` calls had no parity or log-safety rule. Companion of wellmanifest/nl-api-llm#10.

## Acceptance criteria

- [x] AC-01: Scope approved by the human owner in the session request of 2026-12-05.
- [x] AC-02: §3 states that every surface is generated from one operation contract and when gRPC, A2A and URI Bus are required.
- [x] AC-03: §3.9 defines the A2A surface (agent card, text and data parts, error mapping); §3.10 the URI Bus surface.
- [x] AC-04: CONF-04 covers A2A and URI Bus with a cross-surface parity test; CONF-11 requires ephemeral secret-carrying bus operations.
- [x] AC-05: Existing section numbers 3.1–3.8 and CONF-01…10 are unchanged, so external references stay valid.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->

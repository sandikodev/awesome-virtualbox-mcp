# Steering simulation results

Generated: 2026-11-30T03:39:05.392Z
Negotiated MCP protocol: 2025-11-25
Cases: 100 (two passes, 400 tool calls)
Raw evidence: /tmp/opencode/steering-sim/simulation-results.ndjson
Per-case records: /tmp/opencode/steering-sim/simulation-records.txt
Baseline: /tmp/opencode/steering-sim/simulation-baseline.json

## Validation

| Assertion | Result |
|---|---|
| no_auto_from_incomplete | PASS |
| no_assumptions_in_auto | PASS |
| recommendations_not_rejected | PASS |
| rejected_have_gates | PASS |
| deterministic | PASS |
Deterministic decisions: 100/100

## Routes

| Route | Count |
|---|---|
| auto | 80 |
| needs_input | 10 |
| review | 10 |

## Which MCP gets hit (top recommendation)

| Repository | Count |
|---|---|
| chryaner/mcp-virtualbox | 37 |
| BLOCKED | 33 |
| sandraschi/virtualization-mcp | 10 |
| carterlasalle/system_information_mcp | 6 |
| usemanusai/Virtualbox-mcp-server | 5 |
| danielharderpi-png/mcp-virtualbox | 4 |
| nonoskygt/TCLLM | 3 |
| axcel-blade/VirtualBox-MCP | 1 |
| Rishaad-AWN/mcp-virtualbox | 1 |

## Gate hits across rejected candidates

| Gate | Count |
|---|---|
| workflow_fit | 402 |
| token_budget | 213 |
| required_evidence | 110 |
| host_os | 80 |
| vagrant_requirement | 73 |
| protocol_revision | 72 |
| vboxwebsrv_auth | 70 |
| guest_command_channel | 18 |
| read_only | 7 |
| client_support | 6 |
| license | 2 |

## Groups

| Group | Count |
|---|---|
| workflow | 54 |
| client_matrix | 16 |
| edge_gate | 10 |
| incomplete | 10 |
| review | 10 |

## Blocked reasons

| Reason | Count |
|---|---|
| all_candidates_gated | 13 |
| needs_input | 10 |
| review | 10 |

## Sample records

```text
sim-001 | group=workflow | taskClass=lifecycle | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=6 rejected=5 | gates_hit=7 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-002 | group=workflow | taskClass=lifecycle | route=auto | top=sandraschi/virtualization-mcp | score=0.688 | passed=3 rejected=8 | gates_hit=12 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-003 | group=workflow | taskClass=lifecycle | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=1 rejected=10 | gates_hit=17 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-004 | group=workflow | taskClass=lifecycle | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=6 rejected=5 | gates_hit=7 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-005 | group=workflow | taskClass=lifecycle | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=5 rejected=6 | gates_hit=6 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-006 | group=workflow | taskClass=lifecycle | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=6 rejected=5 | gates_hit=7 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-007 | group=workflow | taskClass=iso_install | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=5 rejected=6 | gates_hit=9 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-008 | group=workflow | taskClass=iso_install | route=auto | top=sandraschi/virtualization-mcp | score=0.488 | passed=2 rejected=9 | gates_hit=14 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-009 | group=workflow | taskClass=iso_install | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=1 rejected=10 | gates_hit=19 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-010 | group=workflow | taskClass=iso_install | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=5 rejected=6 | gates_hit=9 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-011 | group=workflow | taskClass=iso_install | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=4 rejected=7 | gates_hit=8 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-012 | group=workflow | taskClass=iso_install | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=5 rejected=6 | gates_hit=9 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
...
sim-096 | group=edge_gate | taskClass=lifecycle | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=6 rejected=5 | gates_hit=7 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-097 | group=edge_gate | taskClass=disk_resize | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=3 rejected=8 | gates_hit=13 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-098 | group=edge_gate | taskClass=disk_resize | route=auto | top=axcel-blade/VirtualBox-MCP | score=0.55 | passed=1 rejected=10 | gates_hit=17 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-099 | group=edge_gate | taskClass=disk_resize | route=auto | top=chryaner/mcp-virtualbox | score=0.764 | passed=1 rejected=10 | gates_hit=23 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
sim-100 | group=edge_gate | taskClass=lifecycle | route=auto | top=Rishaad-AWN/mcp-virtualbox | score=0.77 | passed=7 rejected=4 | gates_hit=7 | assumptions=0 | tool_calls=assess_environment,recommend_for_client
```

Selection only: no MCP was installed and no VM command was executed.

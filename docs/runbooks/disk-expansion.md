# Runbook: guest disk space did not increase after adding a VHD

Status: **decision tree and diagnostic plan; mutation steps are planned and require explicit approval**. This is the first end-to-end operator scenario for the larger architecture described in [`docs/architecture.md`](../architecture.md).

## Scenario

An operator adds disk space to a VirtualBox VM, either manually in the Windows VirtualBox application or through an agentic assistant. The operation appears to succeed. Inside the guest VM — in the recorded example, `LiberNT` — the reported free space is still the old value. The operator wants the agent to diagnose and resolve the issue, including inside the guest OS if needed.

Known local facts from the recorded environment:

- Host: Windows 11, VirtualBox 7.2.x, `VBoxManage.exe` under `C:\Program Files\Oracle\VirtualBox\`.
- Guest VM UUID: `79337b7d-b1eb-49c0-ab69-695c02def056`.
- Client: OpenCode.

## Important correction: the Extension Pack is not the fix

Oracle VM VirtualBox **Extension Pack** provides USB 2/3, NVMe encryption, PXE booting, and RDP improvements. Guest Additions provide integration features such as shared folders and display drivers. **Neither is the mechanism for expanding a virtual disk or its guest filesystem.** Recommending an Extension Pack install for this problem would be a wrong recommendation — exactly the kind of error the steering layer exists to prevent.

The real fix happens in two possible places:

1. The virtual disk must actually be enlarged or a new disk must be attached correctly (host/VirtualBox layer).
2. The guest partition and filesystem must be extended into the new space (guest OS layer).

## Two branches

| What the operator did | Why the guest still shows old space | Where the fix happens |
|---|---|---|
| Attached a **new** VHD | The disk is uninitialized, unpartitioned, or unmounted. `C:` was never extended. | Guest: initialize → partition → format → mount, or extend the existing volume onto it |
| **Expanded an existing** VHD/VDI file | The virtual disk grew, but the guest partition and filesystem did not | Guest: extend partition, then extend filesystem |

These branches must not be confused. Attaching a new VHD does not grow `C:` automatically; expanding a file does not resize the filesystem automatically.

## Read-only diagnosis checklist

Run these before proposing any change. Every command and its output goes into the evidence log.

### Host / VirtualBox layer

- `VBoxManage showvminfo <uuid>` — power state, controller/attachment layout, snapshots.
- `VBoxManage list volumes` — registered media.
- `VBoxManage showhdinfo <disk>` — virtual capacity and format (`VDI`, `VHD`, `VMDK`).
- Confirm whether a snapshot exists. A snapshot can block or redirect a resize.

### Guest layer (Windows guest)

- `Get-Disk`, `Get-Partition`, `Get-Volume` — raw disk size, partition layout, filesystem size.
- Check whether unallocated space exists and whether it is adjacent to the target partition.
- Check for a recovery partition between the target partition and the unallocated space.

### Guest layer (Linux guest)

- `lsblk`, `df -h` — device and filesystem sizes.
- Determine filesystem type before choosing `resize2fs` or `xfs_growfs`.

## Likely causes

| Cause | Symptom | Fix layer |
|---|---|---|
| Snapshot exists | Resize blocked or applied to the wrong layer | Host, after approval |
| Disk resized while VM was running | Virtual capacity unchanged | Host, with VM powered off |
| Disk not rescanned by guest | Guest sees old geometry | Guest rescan |
| Free space not adjacent to target partition | `Extend Volume` unavailable | Guest partition layout change |
| Recovery partition blocks extension | Unallocated space separated from `C:` | Guest, high-risk, explicit approval |
| Linux guest | `diskpart` is irrelevant | `growpart` + filesystem-specific tool |
| Credentials passed in `guestcontrol` arguments | Credential leakage into logs | Use WinRM/SSH with secure handling, never command arguments |

## Agent workflow

| Phase | Action | Safety rule |
|---|---|---|
| 0. Profile and consent | Confirm VM UUID, disk, guest OS, snapshot policy, credential policy | `needs_input` if any fact is missing |
| 1. Read-only diagnosis | Run the checklist above | No mutation; log every command |
| 2. Decision and plan | Typed route plus before/after expected values and named steps | Every step has `why` / `why_not` |
| 3. Approval | Ask explicitly before each mutating step | No silent continuation |
| 4. Execution | Host resize if needed, then guest partition/filesystem extension | Pinned versions; no credentials in arguments; rollback path ready |
| 5. Verification | Re-query guest free space and compare with the plan | Save evidence; feed finding back into the index |

## Steering support

The `disk_resize` task class is implemented in `data/steering.json`. It adds four task-specific required fields — `guest.existingVmUuid`, `host.diskIdentifier`, `host.snapshotPolicy`, and `workflow.storageAction` — so an incomplete profile stops at `needs_input`. It also adds a `guest_command_channel` hard gate that disqualifies candidates with neither SSH nor WinRM, because partition and filesystem work cannot be done without one.

Three cases in the 100-case simulation cover this scenario; see [`docs/simulations.md`](../simulations.md). They select `chryaner/mcp-virtualbox` at `0.764` for the standard Windows case. Selection does not execute anything: the mutations below still require the consent-gated operations layer.

## Implemented read-only workflow

`scripts/plan_disk_expansion.py` performs phases 1, 2, and 5. It never mutates a VM.

```bash
# Phase 1: read-only host diagnosis.
python3 scripts/plan_disk_expansion.py diagnose --vm-uuid 79337b7d-b1eb-49c0-ab69-695c02def056

# Phase 2: emit a gated step plan with before/after checkpoints.
python3 scripts/plan_disk_expansion.py plan \
  --diagnosis /tmp/opencode/disk-expansion/diagnosis-<timestamp>.json \
  --guest-os windows --storage-action expanded_vhd

# Phase 5: re-read host capacity and compare with the diagnosis.
python3 scripts/plan_disk_expansion.py verify --plan /tmp/opencode/disk-expansion/disk-<timestamp>.json
```

The diagnosis parses power state, snapshot count, controller attachments, and disk capacity from `showvminfo` and `showhdinfo`. The plan emits step IDs `g1` (guest read-only baseline), `h1` (host resize, high risk, approval required), `g2` (guest partition/filesystem extension, high risk, approval required), and `v1` (guest verification). Mutating steps carry explicit `approvalId` values (`<plan-id>-h1` and `<plan-id>-g2`); read-only steps carry `null`. Guest commands are explicit templates with `<approved-size-mb>` and `<resize-command>` placeholders; no credentials are embedded. Guest execution requires the MCP selected by `recommend_for_client` and is not performed by this script.

The verifier reports `host_changed` only when virtual capacity differs from the baseline. Guest filesystem space must still be confirmed through the guest command channel. See [`docs/verification.md`](../verification.md) for the MCP-level smoke test.

## Safety rules

- Never delete or merge a snapshot without explicit approval and a backup.
- Never pass guest credentials as `VBoxManage guestcontrol` arguments.
- Never mutate a VM before the read-only diagnosis is complete and logged.
- Never silently switch between the "new VHD" and "expanded VHD" branches.
- Treat a recovery-partition move as high-risk and require a separate confirmation.
- Record before and after values for virtual capacity, partition size, and filesystem free space.

## Evidence template

```text
run: disk-expansion-<timestamp>
vm_uuid: 79337b7d-b1eb-49c0-ab69-695c02def056
branch: new_vhd | expanded_vhd
route: needs_input | review | auto
host_before: virtual_capacity=..., snapshots=...
guest_before: disk=..., partition=..., filesystem_free=...
plan_step_ids: ...
approval_ids: ...
guest_after: filesystem_free=...
verdict: resolved | blocked | needs_more_input
```

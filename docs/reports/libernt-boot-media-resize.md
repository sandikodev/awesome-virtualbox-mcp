# LiberNT boot media and partition sizing report

This file is the review-ready draft for a GitHub issue in [`LiberNT/LiberNT`](https://github.com/LiberNT/LiberNT). It is evidence-backed and intentionally framed as an investigation request, not as a definitive root-cause claim. No credentials or host-specific personal paths are included.

## Title

Installed system partition is 1.9 GiB on a 16 GiB GPT disk after upgrade-style setup; ISO boot path needs workarounds in VirtualBox on a Hyper-V host

## Body

### Summary

When running LiberNT in VirtualBox 7.2.22 with a 16 GiB GPT virtual disk, the installed guest reported only a 1.9 GiB NTFS system partition. The virtual disk capacity was correct, but the installed partition did not use the available space. Booting the installer ISO also required optical/DVD attachment and, for WinPE testing, a temporary switch from EFI to BIOS firmware. The installed OS itself booted normally after the partition was extended offline.

I am reporting this as an investigation request rather than asserting a single root cause. The workaround succeeded, but it may be compensating for an installer sizing issue, boot-media handling issue, a VirtualBox-on-Hyper-V firmware issue, or a combination of these.

### Environment

- Architecture: amd64
- Build type: release, clang
- Build shown by setup: `LiberNT CIAA 7-amd64-dev 20261128-80f8bbe`
- Build identifier from the ISO name: `LiberNT-clang-amd64-release-80f8bbea540.iso`
- Host: Windows 11, VirtualBox 7.2.22r175245
- Host virtualization: Hyper-V is active; `VBox.log` contains `Provider = "HyperV"`, `NEM:` lines, and `CPUM: Enabled fixed-range MTRRs and 16 (virtualized) variable-range MTRRs`
- VM: `LiberNT`, firmware EFI, Secure Boot off, no snapshots
- Virtual disk: `LiberNT.vdi`, 16384 MB, GPT
- Storage controller: AHCI port 0 for the installed disk

### Expected behavior

1. `INSTALL.md` says Setup can create, delete, format, shrink, and extend partitions. On a 16 GiB target disk, I expected the installed system partition to use the disk, or the documented reason for keeping it at 1.9 GiB to be visible.
2. The bootable ISO should boot through a documented, supported firmware and attachment path.
3. After installation, a 16 GiB virtual disk should not leave roughly 14 GiB unallocated without explanation.

I am not claiming that LiberNT Setup cannot resize partitions in general. PR #122 verified shrink/grow behavior on LiberNT against Windows 11. This report asks why that capability did not produce a full-disk partition in this detected-installation path.

### Actual behavior

Before the fix, the disk layout was:

```text
Disk: 33554432 sectors, 16.0 GiB
P1: 2048    - 206847   100.0 MiB  EF00  EFI system partition
P2: 206848  - 239615   16.0 MiB   0C01  Microsoft reserved
P3: 239616  - 4192255  1.9 GiB    0700  Basic data partition
```

The installed OS was on partition 3. WinPE setup identified it as:

```text
Drive 0 Partition 3 - LiberNT 7-amd64-dev 20261128-80F8bbe
```

The ISO contained Windows PE-style installer media:

```text
boot.wim
bootmgr
setup.exe
EFI/boot/bootx64.efi
EFI/LiberNT/Boot/winload.efi
```

Boot observations:

- ISO attached through a USB-storage path was marked `temp eject`; boot fell through to the installed disk.
- ISO attached as optical/DVD media was reachable.
- A temporary BIOS firmware boot reached the WinPE installer environment.
- Restoring EFI firmware preserved the installed OS boot path.
- GUI input inside WinPE was unreliable; one accidental installer click caused a runaway setup process and the VM was powered off without applying an install.

The VirtualBox log evidence overlaps with the Hyper-V/MTRR issue described in #68. I am not claiming that this is the same failure: the installed EFI OS booted successfully here, while the boot ISO path was the fragile part. I include the log details because they may explain part of the boot behavior.

Documentation note: `INSTALL.md` states that Setup can create, delete, format, shrink, and extend partitions, and PR #122 verified shrink/grow behavior. The WinPE run here detected an existing installation and offered only the upgrade-style path on the 1.9 GiB partition. I did not find a supported in-guest step in that path to extend it into the remaining free space, so I used the offline host-side method described below.

### Workaround used

No guest credentials were passed in command-line arguments. No snapshot or installer change was applied.

1. Backed up the VDI.
2. Cloned VDI to VHD with `VBoxManage clonehd`.
3. Attached the VHD on the Windows host with elevated `diskpart`.
4. Ran `select disk`, `select partition 3`, `extend`.
5. Verified partition and NTFS sizes, detached the VHD.
6. Verified GPT offline with `gdisk`.
7. Cloned the VHD back to VDI and swapped the VM to it.
8. Booted the installed OS successfully.

After the workaround:

```text
P3: 239616 - 33554398, 15.9 GiB
NTFS volume: 17057167360 bytes
```

The same installed system booted to the desktop afterward.

### Questions for maintainers

1. Is a 1.9 GiB system partition expected when installing to a larger disk?
2. Given that Setup documents shrink/extend support, why did this upgrade-style path leave roughly 14 GiB unallocated?
3. Is there a supported in-guest extend step for an already installed system on GPT/NTFS?
4. Which ISO boot paths are supported in VirtualBox: USB storage, optical/DVD, EFI, BIOS, or a subset?
5. Is `EFI/LiberNT/Boot/winload.efi` intended to be the normal EFI boot entry for this ISO?
6. Are there known WinPE input issues under VirtualBox that should be documented?
7. Does LiberNT distinguish between VHD and VDI boot layouts, or is the format irrelevant to the boot manager?

### Related issues reviewed

- #591 — ISO bootcd installer image fails to boot properly in UEFI mode on real hardware. A maintainer noted that the UEFI boot store and `winload.efi` were added to the ISO tree in builds from 2026-11-25 onward. This report uses a 20261128 build and VirtualBox rather than a real-hardware USB writer, so it may be distinct.
- #717 — Boot hang/freeze/loop with a second-stage issue when booting the ISO from USB, while CD/Ventoy paths behaved differently. This is the closest match to the USB-versus-optical observation here, though on different hardware/hypervisors.
- #68 — UEFI boot mode not supported on VirtualBox. It documents a VirtualBox firmware MTRR crash on Hyper-V hosts and the `VBoxInternal/CPUM/MtrrVarCountIsVirtual` workaround. The VM log here shows the same Hyper-V/NEM and 16-variable-MTRR environment, but the installed EFI OS booted successfully, so this report does not duplicate the black-screen case.
- #572 — Setup from bootcd on BIOS fails at "Installing the bootloader" on a VHDX target, works on VHD. It confirms that virtual disk format and sector geometry can affect bootloader installation. This report used VDI/VHD conversions only for offline repair and did not observe that exact setup error.
- #678 — Feature request to let the Windows-hosted installer select an existing partition. It is related to the upgrade-only behavior seen in WinPE setup, but this report is about partition sizing and boot media rather than partition selection UI.
- PR #122 — Verified NTFS shrink and grow inside LiberNT against Windows 11. This is why the report asks about the specific upgrade-style path rather than claiming that resize support is absent.
- PR #784 — Current live media carries `boot.wim` and behaves like Windows PE, matching the ISO structure observed here.

### Evidence notes

The resize result was verified offline with `gdisk` and in Windows with `Get-Partition` / `Get-Volume`. The VM booted successfully after the swap. The original VDI and temporary repair files were retained during verification and removed only afterward at the operator's request.

I can provide additional logs, raw GPT dumps, or a minimal reproduction ISO/disk set if useful.

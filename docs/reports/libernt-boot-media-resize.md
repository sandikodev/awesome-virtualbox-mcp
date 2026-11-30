# LiberNT boot media and partition sizing report

This file was published as [LiberNT issue #1083](https://github.com/LiberNT/LiberNT/issues/1083). It is evidence-backed and intentionally framed as an investigation request, not as a definitive root-cause claim. No credentials or host-specific personal paths are included.

## Title

Bootable ISO does not boot when an installed VHD is also attached, even with boot priority set

## Body

### Summary

I installed LiberNT into a small (~2 GB) VHD initially, only to test the installer ISO with the smallest practical VM specification. That installation completed normally. I then raised the VM resources step by step — CPU, VRAM, processor count, RAM, and finally the disk size up to 16 GB — to find a stable minimal configuration.

After the disk was enlarged, Disk Management inside the installed LiberNT sees the 16 GB disk correctly, but the volume that contains the OS is still about 2 GB. The virtual disk grew; the system volume did not, so it needs to be stretched.

My intended next step was to stretch that volume from a bootable recovery environment, the same way I would with a mainstream Windows or Linux system using recovery/WinPE media. This is where the actual problem starts: when the installed VHD and the LiberNT bootable ISO are both attached to the VM, the machine will not boot from the ISO, even after I set the ISO as the boot device. I do not know the cause.

As a workaround I extended the VHD from the Windows host with `diskpart`. The same installed system then booted normally with a ~15.9 GiB volume. That confirms the OS and its partition were healthy and could be extended, but it does not solve the bootable-media problem. Booting into the LiberNT bootable environment is the issue I want to raise here, not the resize itself.

### Chronology

1. Created a VM with a ~2 GB VHD and installed LiberNT from the ISO. The goal was only to test the installer with minimal specs, and the install succeeded.
2. Gradually increased CPU, VRAM, processor count, RAM, and the virtual disk size, ending at a 16 GB disk, to reach a stable minimal configuration.
3. Booted the installed system and checked Disk Management: the disk is 16 GB, but the OS volume is still ~2 GB. It needs to be stretched.
4. To stretch a system volume, I expected to boot from a bootable/recovery environment, as is common with Windows and Linux recovery or WinPE media.
5. Attached the LiberNT bootable ISO while the installed VHD remained attached, and set the ISO as the first boot device. The VM still did not boot into the bootable ISO. Changing boot priority did not help.
6. Workaround: on the Windows host running VirtualBox, I attached the VHD with elevated `diskpart`, extended the partition and NTFS volume, detached it, and booted the VM again. The OS booted normally at ~15.9 GiB.

### Expected behavior

With the installed VHD and the LiberNT bootable ISO both attached, selecting the ISO as the boot device should boot into the LiberNT bootable/recovery environment, where the system volume can be extended. I would also like to know the supported way to extend the system volume after an installed VHD has been enlarged.

### Actual behavior

The VM continues to boot into the installed system instead of the bootable ISO. Setting the ISO as the first boot device does not change this. I could only complete the volume stretch from the Windows host with `diskpart`, not from the bootable environment I expected to use.

Layout evidence before and after the workaround:

```text
Before:
Disk: 33554432 sectors, 16.0 GiB, GPT
P1: 2048    - 206847   100.0 MiB  EF00  EFI system partition
P2: 206848  - 239615   16.0 MiB   0C01  Microsoft reserved
P3: 239616  - 4192255  1.9 GiB    0700  Basic data partition (OS volume)

After the host-side extend:
P3: 239616  - 33554398  15.9 GiB
NTFS volume: 17057167360 bytes
```

The installed system booted normally after the extend. No installer or snapshot change was applied, and no guest credentials were passed in command-line arguments.

### Questions for maintainers

1. Why does the bootable ISO not boot when the installed VHD is also attached, even with boot priority set to the ISO?
2. Which attachment path and firmware combination is supported for booting the ISO on a VM that already has an installed disk (USB storage, optical/DVD, EFI, BIOS, or a subset)?
3. What is the supported way to extend the system volume after enlarging an installed VHD — from the bootable/WinPE environment, or in-guest?
4. Is `EFI/LiberNT/Boot/winload.efi` the intended EFI boot entry for this ISO?
5. Does LiberNT treat VHD and VDI boot layouts differently, or is the disk format irrelevant to the boot path?

### Environment notes

- Architecture: amd64, release build (clang)
- Build shown by setup: `LiberNT CIAA 7-amd64-dev 20261128-80f8bbe`
- ISO name: `LiberNT-clang-amd64-release-80f8bbea540.iso`
- Host: Windows 11, VirtualBox 7.2.22r175245
- VM firmware: EFI, Secure Boot off, no snapshots
- The host had Hyper-V active; `VBox.log` shows `Provider = "HyperV"`, `NEM:` lines, and `CPUM: Enabled fixed-range MTRRs and 16 (virtualized) variable-range MTRRs`. I am listing this as environment context only, not as a conclusion about the cause. The installed EFI OS itself booted fine.

### Related issues reviewed

- #591 — UEFI ISO boot failures on real hardware, with `winload.efi` and the boot store added to ISO builds from 2026-11-25 onward. This report uses a 20261128 build in VirtualBox, so it may be distinct.
- #717 — Second-stage boot problems when booting the ISO from USB while CD/Ventoy paths behaved differently. Close to the boot-media observation here, though on different hardware/hypervisors.
- #68 — VirtualBox UEFI black screen on Hyper-V hosts involving MTRR behavior. The host environment overlaps, but the installed EFI OS booted here, so this is not the same observed failure.
- #572 — Bootloader installation differs between VHDX and VHD on BIOS Hyper-V VMs. Relevant to media-format sensitivity, not the same error.
- #678 — Installer partition-selection feature request. Related to existing-installation handling, but not the bootable-media problem described here.

The resize result was verified offline with `gdisk` and in Windows with `Get-Partition` / `Get-Volume`. I can provide additional logs, raw GPT dumps, or a minimal reproduction set if useful.

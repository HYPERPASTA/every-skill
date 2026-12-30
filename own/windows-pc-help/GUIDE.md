---
name: windows-pc-help
description: Fix a slow, crashing or misbehaving Windows PC by finding the cause first and changing one thing at a time.
---
# Windows PC help

**Rules:** look before changing. One change at a time, with a way back. No "cleaner", "booster" or driver-updater programs. Do not turn off security, updates or services as a guess.

1. **Pin it down:** what exactly happens, since when, what changed then (update, new program, new part), always or sometimes?
2. **Read the evidence**
   - Reliability history: `perfmon /rel`
   - Errors: `Get-WinEvent -FilterHashtable @{LogName='System','Application';Level=1,2;StartTime=(Get-Date).AddDays(-3)} -MaxEvents 40`
   - Load: `Get-Process | Sort-Object CPU -Descending | Select-Object -First 15`; memory, disk and GPU in Task Manager
   - Disk: `Get-PhysicalDisk | Get-StorageReliabilityCounter`, free space with `Get-Volume`
   - Start-up: `Get-CimInstance Win32_StartupCommand`
3. **Say the likely cause and the proof** before the fix. If there are two causes, do the test that tells them apart.
4. **Usual causes**
   - Slow: full disk, memory full, a stuck program, heat, power mode, a scan running
   - Crashes and blue screens: graphics driver, unstable overclock or memory profile, heat, failing disk or memory (`mdsched`)
   - Freezes in games: wrong refresh rate, driver, overlay programs
   - Network: test by cable, then router, then DNS
   - Damaged Windows files: `DISM /Online /Cleanup-Image /RestoreHealth`, then `sfc /scannow` (both as administrator)
5. **Before a risky change** (registry, driver, BIOS, partitions): a restore point or an export, and a backup of files that matter. Get a clear yes.
6. **Prove it:** repeat what failed, or measure the same number again. Say what was changed and how to undo it.

A disk that reports errors: copy the important files first, repair later.

# Carbon study operations

## 3 December 2026: initial audit

Repository `main` was fast-forwarded from `d69b3bfd` to `63b21e95` before the first study milestone. Unrelated untracked power-board files were preserved. The carbon folder was initially empty.

Parallels Desktop 27.0.1 reports a valid licence and the existing `Windows 11 (1)` VM is running. ANSYS 2024 R2 and 2026 R1 are installed; ACP 2026 R1 build 2026-02-02 is present. Initial process inventory found no running ANSYS solver. Host free space was approximately 305 GB decimal; guest C: approximately 40 GB. Do not launch a large damage campaign without a new storage check and bounded result-output budget. No previous campaign storage latch is cleared by this study.

An ACP `--help` probe in the default guest execution context did not return within 60 seconds. Its exact process/command was reconciled, and only the probe process was stopped. This is not a simulation or a successful ACP licence checkout. The LicensingSettings CLI responded with supported commands; native licence availability still needs verification.

The provided STEP files were copied byte-for-byte. `model/audit_geometry.py` independently compared OpenCASCADE solid volume with the annular analytic volume and verified length after explicit inch-to-mm import. Both passed. Source PDF first pages were rendered and visually reviewed. Outstanding engineering inputs are recorded in `configs/study_scope.json`.

No production solve has been dispatched. No recurring automation has been created or restarted.

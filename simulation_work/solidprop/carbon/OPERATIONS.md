# Carbon study operations

## 3 December 2026: initial audit

Repository `main` was fast-forwarded from `d69b3bfd` to `63b21e95` before the first study milestone. Unrelated untracked power-board files were preserved. The carbon folder was initially empty.

Parallels Desktop 27.0.1 reports a valid licence and the existing `Windows 11 (1)` VM is running. ANSYS 2024 R2 and 2026 R1 are installed; ACP 2026 R1 build 2026-02-02 is present. Initial process inventory found no running ANSYS solver. Host free space was approximately 305 GB decimal; guest C: approximately 40 GB. Do not launch a large damage campaign without a new storage check and bounded result-output budget. No previous campaign storage latch is cleared by this study.

An ACP `--help` probe in the default guest execution context did not return within 60 seconds. Its exact process/command was reconciled, and only the probe process was stopped. This is not a simulation or a successful ACP licence checkout. The LicensingSettings CLI responded with supported commands; native licence availability still needs verification.

The provided STEP files were copied byte-for-byte. `model/audit_geometry.py` independently compared OpenCASCADE solid volume with the annular analytic volume and verified length after explicit inch-to-mm import. Both passed. Source PDF first pages were rendered and visually reviewed. Outstanding engineering inputs are recorded in `configs/study_scope.json`.

No production solve has been dispatched. No recurring automation has been created or restarted.

## Native verification milestone

`mapdl_probe_001` and `_002` completed with exit code 0 under Mechanical Enterprise 2026 R1.02, two SMP cores. They solve only a synthetic steady annular conduction benchmark and write a base-surface mesh for ACP. `_002` explicitly sets SI units and shell attributes. The native thermal result passes analytical temperature, heat-flow and reaction-balance checks. One nonfatal CDWRITE attribute warning remains; it is recorded, not hidden. No thermal properties or firing history for the actual assembly have been assumed.

ACP obtained a licence in the interactive guest user's context. `acp_probe_001` failed because embedded ACP does not define `__file__`; `_002` failed because `DB.create_model` is not the installed API. `_003` successfully imported the CDB but left its unit system undefined. All are retained and superseded. `_004` uses the documented `DB.import_model` API with explicit MKS source/model units and saves the reference `.acph5`. Its 576 outward element normals, dimensions and native 612-node/576-element counts pass the independent audit. No design plies are assigned. Each corrected probe used a fresh folder after the former process exited.

All native input, output, script and terminal records are copied under `runs` and byte-verified against their runtime originals. Git attributes disable text normalization for sealed CAD and run records. The initial commit normalized STEP line endings in Git; the next milestone restores the exact user-supplied bytes and verifies staged blobs against the source manifest. No source geometry was changed.

`validation/native_preflight.json` is reproducible with `python3 model/audit_preflight.py`. `docs/input-audit.tex` is an input/readiness report, not a simulation conclusion. The physical study remains waiting for layer thickness, fitting geometry, loading history and qualified laminate/interface data. It is not running unattended.

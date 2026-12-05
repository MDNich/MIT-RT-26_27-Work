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

## First-run screening, 3 December local / 4 December UTC

The user authorized equal cured properties for 80 C / 1 h and 55 C / 2 h and requested an end-to-end first run with an RT-template Beamer deck. Use the explicit assumptions in `configs/first_run_assumptions.json`. No cure chemistry or cure residual stresses are being inferred. The remaining fitting/thermal inputs were requested asynchronously; an idealized 50 mm sleeve joint and a 100 K, 10 s prescribed solid-bore-temperature pulse are used for this screening. Neither is a measured firing condition.

Host reserve is 250 GB and guest reserve 20 GB for this bounded study (initial available 302 GB / 38 GB). `launch_first_run.ps1` holds an exclusive dispatch file handle, refuses active native solvers and existing runtime folders, hashes inputs and records terminal status. `run_first_cases.py` dispatches only explicit IDs, stops at uncertain outcomes, and byte-verifies retained evidence copies. No recurring automation or old worker was restarted.

`acp_build_001` inspected the installed native API. `acp_build_002` created/exported 2-, 4- and 6-pass ACP laminates using the explicit assumed lamina card, correct single-pass thickness and alternating +/-54.73 degree directions. `pressure_p2_001` is a rejected attempt: ACP CDB import ended in BEGIN mode and subsequent loads/constraints were ignored. A new `pressure_p2_002` restores PREP7 after import; it completed with no errors/warnings and the correct end-force balance. `thermal_001` completed without solver errors.

The next dispatch initially returned a Parallels SDK argument error. Guest process inventory and missing runtime directory verified that `pressure_p4_002` had not launched before the same ID was dispatched again. An explicit two-second gap was added between serial guest dispatches. Refinements and local cohesive models remain subject to result auditing.

## Joint paths and numerical limits

The original CF/epoxy joint run terminated after cohesive damage at load fraction about 0.829. A first postprocessing attempt double-counted a reaction at a coupled dependent node; `joint_cf_epoxy_post_001` is rejected for force reporting. `joint_cf_epoxy_post_002` removes that dependent node from the reaction sum and has a maximum imbalance below 0.001%. Subsequent joint generators constrain and sum only independent loaded nodes. No failed or superseded record was overwritten.

`joint_ply_ply_002` completed the prescribed displacement without positive native damage energy. `joint_epoxy_aluminium_002` terminated after damage because a continuum element distorted. All partial postprocessors explicitly exclude debug substep 999999. Numerical termination and the peak along a converged prefix are not declared physical burst events.

The CF/epoxy mesh control changed first damage from roughly 840 to 790 psi equivalent axial load (6%). The epoxy/aluminium mesh control changed it from roughly 600 to 480 psi (20%): its first-damage onset is not mesh converged. This limitation will be reported rather than hidden or pursued with an open-ended refinement campaign. The independent conservative thermal solution agrees with the native peak within about 0.5%, with an independently closed heat balance. Pressure end-profile oscillations seen during visual review prompted explicit full-integration shell controls before publication.


## First-run completion and publication

The bounded study is complete. Final pressure results use full-integration SHELL181 (`KEYOPT(3)=2`, `KEYOPT(8)=2`): `pressure_fine_002` for two passes and `pressure_p4_003` / `pressure_p6_003` for four/six. `pressure_p2_003` is the coarse two-pass control. At 850 psi the mid-length radial displacements are approximately 0.083 / 0.021 / 0.013 mm. Coarse-to-fine two-pass displacement changes 5.6% (reported as 6%); the earlier reduced-integration estimate is superseded. End-profile peaks are not presented as converged quantities. All four final pressure runs have zero native errors/warnings and closed axial force balance.

The epoxy/aluminium increment control (`joint_al_time_001`, converged states read in `joint_al_time_001_post`) changes onset by less than 0.1%. This does not remove the separate 20% joint mesh sensitivity. CF/epoxy and epoxy/aluminium source solves, including their controls, terminate numerically after damage. Successful postprocessing exit codes describe read-back, not completion of the underlying nonlinear source solve. Only converged states are published; debug substep 999999 is excluded. The ply/ply case completes its imposed displacement without positive damage energy, not with a demonstrated ultimate capacity.

No further refinement is queued. Prepared but unused inputs remain preserved; they must not be dispatched automatically. `validation/first_run_registry.json` is the final evidence map. `validation/retained_native_binaries.json` records hashes of the local result/database files; repository ignore rules keep large solver binaries local. CSV results, native logs, sealed input decks, ACP models and all figure/table sources are retained for review. The archived input-audit report describes the earlier readiness milestone and is not the final result deck.

At 2026-12-04 03:38 UTC, the guest had no active ACP/MAPDL process. Host free space was about 298 GB; guest free space about 39 GB, above the 250/20 GB reserves. No automation or dedicated keep-awake was created. The final six-slide Beamer deck uses the triangular-leading-edge RT template and genuine Matplotlib PGF/pdfLaTeX figures. The main conclusion is conditional: prioritize actual fitting and interface characterization; no calibrated minimum pass count or burst pressure follows from this first run.


## 4 December: hollow rings, bonded end-face lips and two bondlines

The user clarified hollow aluminium rings at both ends with a lip bonded to the cut cross section of the case, and requested 5/10-thou adhesive. `configs/ring_lip_revision_20261204.json` records exact conversions of 0.127/0.254 mm, preserves the earlier approximately 50 mm potted length and leaves unspecified ring/lip dimensions explicit. The original issue suggests an internal ring through its reference to the innermost CF layer; this is evidence for an interpretation, not a supplied cross-section drawing.

A clarification was requested for the ring position, wall thickness, lip axial thickness and radial coverage, and whether the selected adhesive thickness applies to both the cylindrical and end-face bonds. No revised native deck or solver run has been dispatched. The published first-run inputs, native results, deck and package are unchanged; their sleeve-only joint did not include the newly specified lip. A fresh geometry revision and fresh run IDs are required for the requested comparison. No old queue is reopened. Concurrent upstream commit `d0ce214c` was fast-forwarded before this scoped input update.


## 4 December: supplied native end-ring CAD

Pulled upstream `8aa2f9c4127c7c3d9d55cdea25307389298d49fc` and copied the two user-directed `tmp/*.SLDPRT` files byte-for-byte into `inputs/geometry/end_rings_20261204`. The source and export manifest records their identities. Failed export attempts 001--003 are preserved: ARM64 PowerShell could launch SolidWorks but failed when marshalling returned document interfaces; attempt 003 additionally reported an already-open document title. Attempt 004 uses a standalone x64 STA C# executable against the existing SolidWorks 2026 SP4.1 process. Both native STEP exports completed with zero load/export errors and warnings. Only the generated CAD and logs are retained for publication, not proprietary interop binaries.

OpenCASCADE volume agrees with native SolidWorks within 1 ppm. Nozzle-carrier meridian is rotationally symmetric, including seal grooves and a tapered aft body. The forward ring has eight radial holes and a main cylinder OD of 147.32 mm (5.800 in), versus the supplied CFRP ID 142.875 mm (5.625 in). A user clarification is pending on this physical fit. No source CAD was modified to force agreement. The native nozzle land radius is 71.4375 mm and shoulder radius 78.359 mm; its nominal metal OD leaves zero adhesive clearance at the original CFRP ID. A local screening model can preserve the metal and place the carbon outside it by the selected adhesive thickness, explicitly recording that assembly assumption.

No ACP/MAPDL process was active at the export audit; guest free space was 38.2 GB, above the 20 GB floor. No recurring work or previous solver queue was started.


## Native nozzle lip comparison: verified pilot and finite cases

`prepare_ring_joint.py` reconstructs the nozzle carrier meridian from the native STEP section and verifies the revolved mesh volume against CAD. The local model retains the native metal, adds a 50.00625 mm bond including the groove fill, and bonds the cut carbon end to the shoulder. The selected 0.127/0.254 mm clearance is applied to both cylindrical land and lip; carbon local ID increases by twice this clearance. The source CAD is unchanged. The remainder of the inserted metal has no bond/contact in this screening model. The model uses an equal-angle 3D stiffness average of the existing ACP lamina card, two effective carbon bands, native axisymmetric PLANE182 and INTER202, and axial pull at the aft cut. It is not an ACP layered-solid export, firing model, or pressure-containment test. The same uncalibrated cohesive law is activated separately at carbon/epoxy, epoxy/aluminium and mid-wall ply/ply.

The small-load pilot 001 used triangles and triggered the documented PLANE182 triangle warning. Pilot 002 uses predominantly quadrilateral elements and changes stiffness by about 0.1%; axial reactions balance within 0.0001%. An independent integration of the native carbon/epoxy tractions agrees with the axial reaction within 0.01%, with the lip carrying about 26% of this small axial test load. Pilot 002 retained one mildly poor quadrilateral angle; the generator splits such rare cells for the six primary cases, retaining shared interface nodes. All prior inputs remain unchanged.

`validation/ring_revision_registry.json` bounds this revision to six nozzle cases (two bondlines, three separately active interfaces), with at most one mesh and one increment control on the governing case. No forward-ring solve is authorized by an inferred fit; the physical diameter question remains pending. One serial native queue and the original dispatch lock are retained. No recurring automation was created.


## Nozzle comparison: first four primary outcomes

The two carbon/epoxy and two epoxy/aluminium cases completed the prescribed 0.6 mm axial pull with closed reaction balance and successful native read-back. First assumed-law damage occurs around 1050/1090 psi equivalent axial load at carbon/epoxy and 750/810 psi at epoxy/aluminium for 5/10-thou bondlines. These are localized initiation events; the paths continue carrying force. They are not calibrated failure pressures. The two 10-thou models retain two mildly skewed quadrilateral elements and their warnings. Two selected controls on the critical 5-thou epoxy/aluminium case are prepared: a 25% smaller mesh size and a halved increment using the identical original mesh.

A displaced-boundary check revealed that the unbonded inserted metal may contact the carbon during the high-pull tail of the 5-thou cases. A separate native displacement read-back is being prepared to bracket this omitted-contact limit. Published interpretation will stop at the first closure; numerical penetration will not be called physical failure or extra capacity. The 850 psi reference and earlier damage onsets will be checked explicitly against this limit. The forward-ring assembly question remains pending.


## Nozzle comparison closure and contact applicability

All six primary cases completed the prescribed pull with native exit code 0 and zero solver errors. Both selected 5-thou epoxy/aluminium controls also completed: the smaller mesh changes damage onset from about 750 to 710 psi equivalent axial load (6%); halved increments give about 740 psi (1%). The finite comparison is closed; no further structural refinement is queued. Main/control axial reaction imbalance stays below 0.01%. The existing mild 10-thou quadrilateral warnings are disclosed. Carbon/epoxy onset remains about 1050/1090 psi for 5/10 thou, while epoxy/aluminium initiates before the 850 psi reference in both thickness cases under the assumed law.

`nozzle_gap_readback_001` is native postprocessing only: it resumes the eight completed DB/RST pairs, reads all saved boundary displacements, and issues no SOLVE command. Its successful receipt and retained CSVs are audited by `model/audit_ring_gap.py`, including source binary/history hashes, initial clearances, time sets and final-displacement agreement. Independent intersections of the native displaced boundaries find positive clearance at 850 psi: about 0.060/0.187 mm for 5/10 thou. The 5-thou unbonded tip first closes around 1600--1650 psi equivalent axial load; the published curves stop at the last positive-clearance state. No 10-thou closure occurs within the imposed pull. All reported damage onsets precede the omitted-contact limit. The mid-wall ply/ply proxy shows no initiation through about 1630/2140 psi within these model bounds; these are not ultimate capacities.

At the final native reconciliation, no ACP/MAPDL solver was active. Host and guest free space were about 287/38 GB, above 250/20 GB reserves. `validation/ring_retained_native_binaries.json` identifies the 20 retained pilot/primary/control DB/RST files. No source input or former result was overwritten, no automation or keep-awake was created, and no uncertain launch was duplicated. The supplied forward-ring fit remains unresolved; it was not solved with an invented diameter.


## Revised deck and source publication checks

The six-slide `docs/ring-revision-slides.pdf` was compiled twice and all pages were rendered and visually reviewed. The editable source ZIP was extracted independently, its tables and genuine Matplotlib PGF/pdfLaTeX figures regenerated, and its deck compiled twice. All six rendered pages match the reviewed main PDF byte-for-byte. Both final builds are free of LaTeX warnings and overfull/underfull boxes. `validation/ring_revision_publication_review.json` records artifact hashes and page review. The previous first-run deck and results remain intact. This publication closes the finite nozzle comparison; a forward-ring/case fit decision is the only geometry blocker to extending the first-run assembly study.


## Forward-ring fit decision and native 3D pilot, 4 December local

The user selected “Keep the CAD rings; model a larger local winding diameter.” Forward local carbon IDs are therefore 5.810/5.820 inches for the 5/10-thou adhesive cases; both native metal files remain unchanged. The 100 mm local carbon domain remains at that diameter; the remote transition to the original mid-body ID is outside this screening model. The 50 mm bond and both lip/cylindrical gaps are retained.

The forward ring contains eight radial holes in the bonded span. A 22.5-degree mirror sector is cut from the actual native STEP (not a revolved section through a hole). Its volume times 16 agrees with the original within 3 ppm. The adhesive bridges the empty hole mouths; bolts or epoxy plugs have not been inferred. A quadratic SOLID187/INTER204 mesh preserves the metal and both effective carbon bands. INTER204 is degenerated to the documented quadratic triangular interface, with all midside nodes present. The material is the same balanced stiffness average as the nozzle, oriented in cylindrical radial/hoop/axial coordinates. Reflection planes constrain circumferential motion; the distant carbon end is axially supported and the outer metal end is pulled.

`forward_5_al_pilot_001` was dispatched alone after verifying no active native solver and about 287 GB host / 38 GB guest free. It uses 51,345 nodes, 30,955 quadratic tetrahedra, 1,714 cohesive faces and a 0.005 mm small pull. Minimum Gmsh scaled Jacobian is 0.55. Outputs retain all nodal solutions/reactions and only cohesive element histories to bound result storage. No primary case is dispatched until the pilot output is audited.


The first forward pilot stopped before solution because E checked the partially supplied quadratic interface before EMORE assigned its remaining nodes. `forward_5_al_pilot_002` defers checking only during interface creation, restores it before solution, and completes with zero errors. A separate read-only native `forward_mesh_check_001` resumes the completed database and runs CHECK. Its exit status is zero, but subsequent inspection shows all 1,714 documented collapsed-edge INTER204s are flagged internally as shape errors. The first revision-002 full case consequently stops before solution. A zero exit code from CHECK is not acceptance. Revision 001 and the remaining revision-002 prepared cases remain preserved and unused.

Pilot axial reactions close to about 5e-10 relative; independent integration of the elastic cohesive law from native displacements differs from the native axial reaction by 0.014%. Full-ring small-load stiffness is about 373 kN/mm; the lip transfers about 18% of this small-load axial force. Quadratic mesh volumes agree with CAD within 1 ppm. Native warnings include documented coincident corners of degenerated INTER204 wedges and slender tetrahedron aspect/angle warnings near the thin bond. They are retained; no solver error or inverted-volume finding is hidden. The revision-002 queue is stopped; no remaining revision-002 case may be dispatched.


The first dispatch request for `forward_5_al_002` returned the transient Parallels SDK “Invalid argument” error. Read-only reconciliation verified no runtime directory, no launch receipt and no active native solver before retry. The retried dispatch has a unique receipt and PID 2592; there is no duplicate solve.


## Forward interface import validation

`forward_5_al_002` exited 1 before solving because full CHECK stored 1,714 interface shape-error flags. `forward_mesh_inspect_001` confirms the intended documented INTER204 degeneration K=L=S, O=P=W. Omitting the redundant S/W slots is rejected: `forward_czm_patch_001` fails with missing midside nodes. Nothing is deleted or rerun under a used identity.

`forward_czm_patch_002` keeps all physical midsides and the documented redundant slots, runs explicit CHECK under SHPP,WARN, and solves an analytical normal-opening patch. For area 0.5 mm2, force 1 N and stiffness 4e13 Pa/m it returns exactly 5e-8 m opening, with no solver error. Warning mode retains diagnostics; it does not establish the quality of an arbitrary mesh. The new full pilot `forward_5_al_pilot_003` therefore first checks SOLID187 strictly with CHECK,ESEL,ERR and requires zero flagged solids. Only then does it enable warning mode for the documented cohesive degeneration. Independent quadratic volumes, coincident interface pairs, native reaction balance and integrated traction are also required. Generic zero-length-edge warnings remain disclosed.

Pilot 003 completed with zero solver errors and zero solid shape-error flags. Its reaction/independent-traction difference remains 0.014%; all sampled final continuum Jacobians stay positive. The six fresh revision-003 primary inputs use the same audited import policy, and only these IDs form the serial queue. `validation/forward_interface_benchmark.json` records the exact patch and the diagnostic exception.

The forward presentation and native-gap readback scripts are prepared while the six-case queue runs. The gap method interpolates the carbon radius in deformed cylindrical/axial coordinates and samples quadratic metal surface faces; it verifies initial gap and last-state native displacement consistency. The larger 1.875 mm candidate mesh is prepared in ignored scratch only (69,493 tetrahedra, minimum scaled Jacobian 0.66); no control solve is launched before primary evidence selects the controlling interface.


## First forward result and clearance qualification

`forward_5_al_003` completed all 50 prescribed substeps with exit 0, no native errors, zero flagged solid shapes and axial imbalance about 1e-7. Its raw assumed-law damage onset is about 1,330 psi equivalent axial load. This raw onset is not yet an applicable assembly conclusion. Independent decoding of its finished native RST reproduces every final native POST1 displacement to about 1e-19 m; no extra native solver was launched. Deformed-surface reconstruction brackets omitted unbonded-tip closure at about 730--760 psi and gives negative clearance at the first 850 psi state. Therefore the bond-only model is limited to the prefix before closure; it cannot claim an intact bond at 850 psi or a physical onset at 1,330 psi. The remaining finite comparisons and controls will carry this explicit limitation.

Two finite controls are selected on the first forward case's usable-range limit: unbonded-tip closure and small-load stiffness. They stop at 0.27 mm pull, beyond the observed closure but before the inapplicable damage tail. The 1.875 mm mesh control retains the baseline 0.009 mm physical pull increment; the original-mesh increment control halves it to 0.0045 mm. Normalized load time differs because the end displacement differs; the cohesive law is rate independent. Both inputs are prepared with fresh identities, to run only after the six primary cases. Their raw damage-onset comparison is intentionally unavailable.

The larger selected mesh may exceed the original 30-minute guest-client wait. `run_ring_cases.py` now accepts `CARBON_GUEST_TIMEOUT_S` (default unchanged at 1800 s). The selected controls will use 5400 s; this changes only the client wait, not the solver input or serial lock. Any timeout still requires process/receipt reconciliation before another launch.

A one-shot `finish_forward_comparison.py` continuation waits for all six existing primary cases to appear in the accepted result audit. It does not dispatch or retry those cases. At that audited boundary it performs the prepared native decoder check and the two selected controls, decodes the finished results and prepares the combined deck and isolated source rebuild. Its final receipt explicitly requires visual review and does not publish or commit. No recurring automation, scheduler or old worker is started. The serial launcher and immutable run directories remain the dispatch guard.


## 5 December: damage-output interpretation correction

Native INTER204 SS/SD read-back of the first forward aluminium case shows shear softening around load time 0.40, while SEND,DAMAGE first becomes positive much later. SEND,DAMAGE is an energy output, not a damage parameter; previous first-positive-energy values must not be called initiation. The earlier interpretation is withdrawn pending the native uniform-patch and traction/separation audit. All sealed inputs, native results and historical documents are retained. Pressure-tube and thermal results are unaffected.

The idle one-shot continuation PID 64082 was stopped with no child/native process and before it dispatched its gap read-back. The active six-case serial queue was left intact. A replacement finite continuation will add one small INTER202/204 output-semantics verification, then retain the already selected checks; this is an audit of existing material interpretation, not an added engineering parameter sweep. Publication now requires an explicit corrected-initiation verification record.

Corrected native SS/SD histories are now extracted for the eight completed nozzle cases and the first two forward aluminium cases. Their separation-based damage law reproduces native traction loss throughout each path to floating-point read-back accuracy, and final means match native ETABLE exports. Independent nodal-jump reconstruction also verifies the integration-point record layouts. Forward 5/10-thou softening is bracketed around 580--610/640--670 psi; nozzle 5/10-thou aluminium softening is around 710--730/770--790 psi. These are equivalent axial loads, not physical failure pressures.

The replacement one-shot continuation is running from `forward_completion_002.log`; it will run the prepared uniform-patch check after all six primary audits, then the original decoder and two controls. New client waits default to 5400 s. The already-running third primary retains its original 1800 s client deadline and must be reconciled if that wait expires; no duplicate launch is allowed.

`forward_5_cf_003` completed in about 27 minutes, before the original client deadline, with exit 0 and no solver errors; the primary queue advanced to `forward_10_cf_003` using the longer client wait. Its corrected softening and omitted-tip closure both lie in the same approximately 700--730 psi load bracket, so no separate valid-prefix onset is claimed. The 10-thou aluminium case keeps approximately 0.10 mm clearance at the first 850 psi state and closes only around 1450--1480 psi. The 5-thou aluminium interface softens earlier, around 600 psi, before its approximately 730--760 psi closure.

`forward_10_cf_003` also completed with exit 0 and no native errors. Its native traction/separation onset is bracketed approximately 820--850 psi, with positive clearance (about 0.10 mm at the first sampled state above 850 psi); omitted-tip closure occurs around 1450--1480 psi. Thus the aluminium interface remains the earlier initiation location among the completed forward cases. The two mid-wall cases are the only remaining primary cases. No new material variation was added.


## Storage reconciliation during the final primary cases

The active run remains the fifth primary case (`forward_5_ply_003`), with one native two-core solver and its wrapper. A read-only guest inventory reports about 38 GB free. Host free space fell to about 259 GB, close to the 250 GB dispatch reserve. Sixteen closed nozzle runtime DB/RST copies were individually SHA-256 compared with their durable `runs` archives, then only the verified duplicates were removed. The archive files, sealed inputs, launch/terminal receipts and all diagnostics remain. This reclaimed about 6.4 GB, bringing host free space to about 265 GB. `validation/redundant_scratch_cleanup_20261205.json` records every retained archive and removed duplicate. No active-run file was touched.

The user reiterated the Matplotlib LaTeX-backend requirement. All four study figure builders use genuine PGF with pdfLaTeX and `text.usetex=True`; vector PDFs and editable PGF sources remain part of the final source package. The final combined deck still requires the finite native checks, a successful isolated rebuild and rendered-page visual review before publication.


## 5 December: primary completion and readback repair

All six forward primaries completed and were archived; the last finished at 06:39 UTC. The continuation then solved `cohesive_output_verify_001` successfully but stopped at its postprocessing assertion at 06:40 UTC. The original patch CSV requested only the first local shear component; the prescribed global UX acts along the second tangent in the triangular INTER204. Full-vector native RST readback, independently checked against prescribed nodal displacements and the original ETABLE columns, resolves this without a new solve. The original CSV and sealed inputs remain unchanged. All ten opening/shear/mixed/compression patches now match the expected traction law; `publication_approved` stays false pending the remaining finite checks.

The two mid-wall cases required a further reporting correction: ETABLE averages distinct physical corner nodes. At tied crack-front edges, shared nodes make that different from an equal three-integration-point average. Reading the preserved full corner records and applying the distinct-node mean reproduces native ETABLE to floating-point precision. The independent integration-point jump reconstruction also passes. Neither mid-wall case shows traction/separation initiation within its computed path. The gap audit brackets 5/10-thou omitted-tip closure at about 700--730/1460--1490 psi equivalent axial load; the first sampled 850 psi gaps are approximately -0.021/+0.101 mm. No post-closure capacity is inferred.

At the 13:37 UTC status reconciliation there was no active native solver or continuation worker. Guest space was about 38 GB, but host space had fallen to about 200 GB, below the existing 250 GB launch reserve. Only about 2.8 GB of remaining closed study binary copies are potential duplicates, not enough to restore that floor. No unrelated files were removed and no reserve was lowered. The next finite native tasks remain `forward_gap_verify_001`, `forward_5_al_mesh_001` and `forward_5_al_time_001`. Do not rerun the original continuation from its start, because its uniform-patch identity already exists. Resume from the verified boundary after storage is restored; do not duplicate any completed run. Final figure/table generation, isolated rebuild, visual review and publication remain pending.


## Final scope and publication, 5 December

The user instructed: “Skip the refinement runs.” `forward_5_al_mesh_001` and `forward_5_al_time_001` are removed from selected controls and listed as explicitly skipped; their sealed prepared inputs remain untouched. The forward launcher no longer permits them through the active registry. No further solve or parameter variation is queued. Forward mesh/increment convergence is not quantified in the final conclusions.

The clearance decoder check was completed from existing native final-state POST1 exports for all six forward primaries, including every nodal displacement and the saved boundary fields. All 50 saved-state times are checked; no additional all-time native POST1 re-export was performed. This scope is explicit in `forward_gap_decoder_native_check.json`. No native process was launched to finish the publication, so the host launch reserve was not lowered.

The final six-slide `docs/end-ring-slides.pdf` uses the supplied RT Beamer styling and genuine Matplotlib PGF/pdfLaTeX figures. Its source ZIP rebuilt independently into six pixel-identical rendered pages. All six final pages were visually reviewed; caption flow and the first-slide subtitle were corrected before the final review. Both builds have zero LaTeX warnings and no overfull/underfull boxes. `end_ring_publication_review.json` records exact artifact hashes. Prior decks, raw results, failed attempts and sealed inputs remain preserved. The latest deck supersedes their historical energy-based initiation labels and identifies the remaining material/contact limits. No recurring automation or dedicated keep-awake assertion was created by this study.

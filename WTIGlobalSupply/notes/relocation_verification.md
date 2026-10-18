# Desktop relocation verification

Checked: 2026-10-11T02:38:38.065219+00:00

Original retained: `C:\Users\admin\OneDrive\WTIGlobalSupply`.
Independent Desktop copy: `C:\Users\admin\Desktop\WTIGlobalSupply`.

Initial comparison: all 2,132 relative file paths, sizes and SHA-256 checksums matched (2,547,173,437 bytes per folder), including hidden/ignored files, raw responses, manifests, logs and .env. No credential contents were displayed. Resolved roots are distinct; Desktop has no symlink/junction/shortcut relationship or shared file identities/hardlinks. All 32 source directories are present. Desktop AGENTS.md and notes/handoff.md were read.

A fresh Desktop .venv was created and requirements installed. Runtime ROOT resolves to Desktop. All 25 regression/transport tests and verification of the 10,151-row national dataset passed. Global and STEO offline rebuilds passed with HTTP disabled; STEO additionally denied all access to the original folder. Reviewed outputs reproduced their counts; all 165 protected production files retained exact hashes. The STEO pilot and additional world PDF comparisons passed. Existing source gaps remain as documented, not new copy failures.

Original stability: all 2,132 source files remained unchanged on a repeated checksum sweep; recursive write monitoring recorded zero events. Windows Restart Manager initially found no processes using the registered source files.

## Why removal was not performed

After verification, 12 regenerated chart/fixture-chart files differ in checksums. No original file is missing and all other original files, including actual datasets/raw/manifests/code/.env, still match. The environment and verification evidence are additional Desktop-only files. Per the explicit instruction to preserve both folders if files differ, the exact OneDrive folder was NOT removed or recycled. No differing files were restored or overwritten to force matching.

Changed existing paths:

- `charts/global_major_producers.png`
- `charts/global_major_producers.svg`
- `charts/global_production_changes.png`
- `charts/global_production_changes.svg`
- `charts/global_world_coverage.png`
- `charts/global_world_coverage.svg`
- `logs/global_fixture_qa/global_major_producers.png`
- `logs/global_fixture_qa/global_major_producers.svg`
- `logs/global_fixture_qa/global_production_changes.png`
- `logs/global_fixture_qa/global_production_changes.svg`
- `logs/global_fixture_qa/global_world_coverage.png`
- `logs/global_fixture_qa/global_world_coverage.svg`

PNG renderer/pixel diagnostics:

- `charts/global_major_producers.png`: pixels identical = False; original Matplotlib version3.10.8, https://matplotlib.org/; Desktop Matplotlib version3.11.2, https://matplotlib.org/
- `charts/global_production_changes.png`: pixels identical = False; original Matplotlib version3.10.8, https://matplotlib.org/; Desktop Matplotlib version3.11.2, https://matplotlib.org/
- `charts/global_world_coverage.png`: pixels identical = False; original Matplotlib version3.10.8, https://matplotlib.org/; Desktop Matplotlib version3.11.2, https://matplotlib.org/
- `logs/global_fixture_qa/global_major_producers.png`: pixels identical = False; original Matplotlib version3.10.8, https://matplotlib.org/; Desktop Matplotlib version3.11.2, https://matplotlib.org/
- `logs/global_fixture_qa/global_production_changes.png`: pixels identical = False; original Matplotlib version3.10.8, https://matplotlib.org/; Desktop Matplotlib version3.11.2, https://matplotlib.org/
- `logs/global_fixture_qa/global_world_coverage.png`: pixels identical = False; original Matplotlib version3.10.8, https://matplotlib.org/; Desktop Matplotlib version3.11.2, https://matplotlib.org/

Continue from the Desktop root using `.venv/Scripts/python.exe`. Original OneDrive paths quoted in AGENTS.md/README/historical notes remain historical references. Detailed safe metadata is in logs/relocation_verification/verification_summary.json and desktop_post_rebuild_comparison.json; private checksum baseline contains no credential values.

No deletion occurred. Resolve/authorize treatment of regenerated-chart differences before any later removal; do not silently overwrite them.

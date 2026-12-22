# Third-party notices

This is an initial inventory, not a complete software bill of materials or a legal compliance determination. Third-party material is not relicensed by the root `LICENSE`. Retain the applicable upstream copyright notices and license texts when redistributing it, and verify the exact licenses and source obligations for each distributed build.

| Component or material | Evidence in this repository | License handling |
| --- | --- | --- |
| systemd v262.3 | `source/README.md`, `source/MANIFEST.txt`, and the bundled image files | systemd has file-specific licensing; preserve and verify upstream notices for the exact source and binaries used. |
| Linux kernel, musl, and BusyBox | Source revisions are fetched by `source/build/fetch.sh`; kernel and BusyBox-derived artifacts are listed in `source/MANIFEST.txt` | Keep each upstream project's license and notices; verify the exact revisions and redistributed artifacts. |
| D-Bus 1.14.10 and Linux-PAM 1.7.4 | `source/README.md` and files listed in `source/MANIFEST.txt` | Preserve upstream licensing and notices; the complete license inventory for the bundled build has not yet been recorded here. |
| OpenDoas | `scripts/doas.wasm`, `scripts/doas.LICENSE`; build version noted in `README.md` | The accompanying license file applies to this component; keep it with redistributed copies. |
| doas-sudo-shim | `scripts/doas-sudo-shim`, `scripts/doas-sudo-shim.LICENSE` | The accompanying ISC license applies to this component; keep it with redistributed copies. |

The repository also contains generated initramfs and WebAssembly artifacts whose complete component-level contents and corresponding source obligations are not enumerated in this file. Before redistributing a release, complete that inventory and ensure the required notices and source are available.

The `web/` submodule is a sibling project, not third-party material; its repository carries its own AGPL-3.0 license. The parent repository's `LICENSE` does not replace that license.

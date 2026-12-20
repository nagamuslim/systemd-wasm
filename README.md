# systemd-wasm build

The web repo goes in `web/`:   git submodule add <your-web-repo-url> web
Rebuild the images into it:    python3 scripts/build_base.py      (needs python3 and xz)
Then commit inside web/ and update the submodule pointer here.

    index.html            redirect to web/
    scripts/, inputs/     image build (build_base.py) and its inputs; doas binary, sudo shim
    scripts/build_base.py rebuilds web/initramfs-systemd3.cpio.xz and the extra-*.cpio overlays: `python3 scripts/build_base.py . --runit-terms`
                          (that command reproduced the shipped initramfs-systemd3.cpio.xz byte for byte when this note was written)
    scripts/set-kernel-release.py   makes uname -r say 7.1.5 (run on web/runtime/vmlinux.wasm)
    scripts/sysext/       sysext-load & co., copied into the image as plain files (edit here, then rebuild)
    source/               port source (build, patches, tests, services, images)
    patches/, docs/       patches for the earlier networking package; docs/previous-networking-README.md is historical
    source/tests/run_tests.py   unified Node tests (groups core, extras, net, t7): `python3 source/tests/run_tests.py --web <web checkout>`
    tests/                network scenarios in the browser guest over the local Tor testbed: testN3.py runs tests/cmds/cmdsN.py
                          (needs BRIDGE_FP and WEB_URL, see the top of testN3.py); dot-testserver.py / https-testservers.py are the
                          loop.test servers some scenarios need (CERT_DIR, WWW_DIR). The scenarios print output for a human to read; no pass/fail

OpenDoas 6.8.2 was built with: CC=<wasm wrapper> ./configure --without-pam --with-shadow --without-timestamp --sysconfdir=/etc
then `make CC=<wasm wrapper>` (pass CC to make too, or the host compiler is used).

## CI image variants

`bash scripts/ci-build-variants.sh` builds and verifies the default, `runit-terms`, and `no-extras` images from committed inputs without checking out `web/`. It writes them and their overlays to `dist/`; `.xz` and `.zst` are built by default. Set `FORMATS=gz,lz4` to add other compressed variants (install with `python3 -m pip install -r scripts/requirements-ci.txt`). The `Build and publish images` workflow verifies pull requests and publishes assets to the rolling `systemd3-latest` release on matching pushes to `main`.

## Licensing

The root [`LICENSE`](LICENSE) applies AGPL-3.0-only to original first-party material in this repository, including that material when included in a build. It does not relicense third-party or upstream-derived material in the repository or generated images. Those components retain their applicable terms; see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). The `web/` submodule is separately licensed under AGPL-3.0 in its own repository.

# Building webtor-wasm here (what worked, Dec 2026)
Sandbox allows github.com, crates.io, conda.anaconda.org. rustup/static.rust-lang.org are blocked and Ubuntu's rustc is too old (edition 2024 needs >= 1.85).
1. micromamba: download `micromamba-*.tar.bz2` straight from https://conda.anaconda.org/conda-forge/linux-64/ (find the file name in `current_repodata.json.zst`), `tar -xjf ... bin/micromamba`.
2. `MAMBA_ROOT_PREFIX=/tmp/mamba micromamba create -y -n rs -c conda-forge rust rust-std-wasm32-unknown-unknown` (about 2 GB).
3. `git clone --depth 1 https://github.com/privacy-ethereum/webtor-rs; cd webtor-rs; rm rust-toolchain.toml; git apply all-fixes.patch (testbed patches 1-5) ; git apply 7-tls-record-fragmentation.patch`
4. `cargo build -p webtor-wasm --target wasm32-unknown-unknown --release` (3 min first time on 1 CPU; run detached and poll, each tool call is limited to 300 s).
5. wasm-bindgen CLI MUST equal the lockfile version (0.2.106; conda-forge only had 0.2.130): `cargo install wasm-bindgen-cli --version 0.2.106 --locked` (about 4 min).
6. `wasm-bindgen --target web --out-dir pkg target/wasm32-unknown-unknown/release/webtor_wasm.wasm` -> `webtor_wasm.js`, `webtor_wasm_bg.wasm`, `webtor_wasm.d.ts`.

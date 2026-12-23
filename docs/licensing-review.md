# Distribution review

Inventory from backend/uv.lock and frontend/pnpm-lock.yaml, including development
and platform alternatives. Wheel METADATA means the installed matching distribution
in backend/.venv or the isolated locked Windows environment. Installed package.json means the matching package under
frontend/node_modules/.pnpm. UNVERIFIED covers absent or ambiguous declarations.

Before publishing a ZIP, choose terms for original code, review PyMuPDF's AGPL
or commercial route and Piper GPL obligations, resolve unverified runtime entries
and retain all required notices and corresponding source where applicable.
Check upstream weight and training-data permissions separately, including
Pratham's noncommercial dataset and Lessac's linked terms. Keep models out of
the archive pending review. Verify generated UI and font notices against the
actual build and check bundled native libraries and codecs separately.
The inventory is a review aid and does not grant redistribution rights.

| Component | Version or revision | Licence | Evidence |
|---|---|---|---|
| BGE-M3 | 5617a9f61b028005a4858fdac845db406aefb181 | MIT | [Model card](https://huggingface.co/BAAI/bge-m3/blob/5617a9f61b028005a4858fdac845db406aefb181/README.md) |
| Whisper Base | ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66 | MIT | [Model card](https://huggingface.co/Systran/faster-whisper-base/blob/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66/README.md) |
| Piper Pratham | c6f97394e50f7b497d4c739188a49a0f1b532767 | UNVERIFIED (weights), dataset CC BY-NC-SA 4.0 | [Voice card](https://huggingface.co/rhasspy/piper-voices/blob/c6f97394e50f7b497d4c739188a49a0f1b532767/hi/hi_IN/pratham/medium/MODEL_CARD) |
| Piper Lessac | c6f97394e50f7b497d4c739188a49a0f1b532767 | UNVERIFIED (weights), dataset Blizzard 2013 terms | [Voice card](https://huggingface.co/rhasspy/piper-voices/blob/c6f97394e50f7b497d4c739188a49a0f1b532767/en/en_US/lessac/medium/MODEL_CARD) |
| Qwen3 4B | 4b / 359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7 | Apache-2.0 | Installed Ollama manifest, application/vnd.ollama.image.license layer |
| Ollama | v0.40.24 | UNVERIFIED | README.md setup version |
| Supabase docs | a6d1df9993087678d00a6a8862339982001b8a05 | Apache-2.0 | data/corpus/SUPABASE-LICENSE.txt |
| Python 3.12/3.13 | no exact runtime pin | UNVERIFIED | Setup / test tooling |
| Node.js | no exact runtime pin | UNVERIFIED | Setup / test tooling |
| uv | no exact runtime pin | UNVERIFIED | Setup / test tooling |
| pnpm | no exact runtime pin | UNVERIFIED | Setup / test tooling |
| Chrome (browser test) | no exact runtime pin | UNVERIFIED | Setup / test tooling |
| Git | no exact runtime pin | UNVERIFIED | Setup / test tooling |
| Python / annotated-doc | 0.0.7 | MIT | Wheel METADATA |
| Python / annotated-types | 0.8.0 | MIT | Wheel METADATA |
| Python / anyio | 4.16.0 | MIT | Wheel METADATA |
| Python / attrs | 26.1.0 | MIT | Wheel METADATA |
| Python / av | 19.1.0 | BSD-3-Clause | Wheel METADATA |
| Python / certifi | 2026.11.20 | MPL-2.0 | Wheel METADATA |
| Python / cffi | 2.1.1 | MIT-0 | Wheel METADATA |
| Python / charset-normalizer | 3.5.3 | MIT | Wheel METADATA |
| Python / click | 8.5.1 | BSD-3-Clause | Wheel METADATA |
| Python / cloudpickle | 3.1.3 | BSD-3-Clause | Wheel METADATA |
| Python / colorama | 0.4.6 | BSD License | Wheel METADATA |
| Python / cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause | Wheel METADATA |
| Python / ctranslate2 | 4.9.4 | MIT | Wheel METADATA |
| Python / cuda-bindings | 13.5.1 | UNVERIFIED | backend/uv.lock |
| Python / cuda-pathfinder | 1.10.0 | UNVERIFIED | backend/uv.lock |
| Python / cuda-toolkit | 13.2.2 | UNVERIFIED | backend/uv.lock |
| Python / distro | 1.9.0 | Apache License, Version 2.0 | Wheel METADATA |
| Python / fastapi | 0.168.3 | MIT | Wheel METADATA |
| Python / faster-whisper | 1.2.1 | MIT | Wheel METADATA |
| Python / filelock | 4.6.2 | MIT | Wheel METADATA |
| Python / flatbuffers | 26.12.11 | Apache 2.0 | Wheel METADATA |
| Python / fsspec | 2026.9.0 | BSD-3-Clause | Wheel METADATA |
| Python / grpcio | 1.86.1 | Apache-2.0 | Wheel METADATA |
| Python / h11 | 0.16.0 | MIT | Wheel METADATA |
| Python / h2 | 4.4.1 | MIT | Wheel METADATA |
| Python / hf-xet | 1.8.2 | Apache-2.0 | Wheel METADATA |
| Python / hpack | 4.2.0 | MIT | Wheel METADATA |
| Python / httpcore | 1.0.9 | BSD-3-Clause | Wheel METADATA |
| Python / httpcore2 | 2.18.1 | BSD-3-Clause | Wheel METADATA |
| Python / httptools | 0.9.0 | MIT | Wheel METADATA |
| Python / httpx | 0.29.0 | BSD-3-Clause | Wheel METADATA |
| Python / httpx-sse | 0.4.3 | MIT | Wheel METADATA |
| Python / httpx2 | 2.18.1 | BSD-3-Clause | Wheel METADATA |
| Python / httpx2-jsfetch | 1.0 | UNVERIFIED | backend/uv.lock |
| Python / huggingface-hub | 2.8.0 | Apache-2.0 | Wheel METADATA |
| Python / hyperframe | 6.1.0 | MIT License | Wheel METADATA |
| Python / idna | 3.22 | BSD-3-Clause | Wheel METADATA |
| Python / iniconfig | 2.3.1 | MIT | Wheel METADATA |
| Python / jinja2 | 3.1.6 | BSD License | Wheel METADATA |
| Python / joblib | 1.6.0 | BSD-3-Clause | Wheel METADATA |
| Python / jsonpatch | 1.49 | BSD-3-Clause | Wheel METADATA |
| Python / jsonpointer | 3.12 | BSD-3-Clause | Wheel METADATA |
| Python / jsonschema | 4.26.0 | MIT | Wheel METADATA |
| Python / jsonschema-specifications | 2025.9.1 | MIT | Wheel METADATA |
| Python / kernels | 0.19.3 | Apache-2.0 | Wheel METADATA |
| Python / langchain-core | 1.9.5 | MIT | Wheel METADATA |
| Python / langchain-protocol | 0.0.22 | MIT | Wheel METADATA |
| Python / langgraph | 1.3.5 | MIT | Wheel METADATA |
| Python / langgraph-checkpoint | 4.4.1 | MIT | Wheel METADATA |
| Python / langgraph-prebuilt | 1.2.0 | MIT | Wheel METADATA |
| Python / langgraph-sdk | 0.4.17 | MIT | Wheel METADATA |
| Python / langsmith | 0.18.0 | MIT | Wheel METADATA |
| Python / markdown-it-py | 4.4.0 | MIT License | Wheel METADATA |
| Python / markupsafe | 3.0.4 | BSD-3-Clause | Wheel METADATA |
| Python / mcp | 1.30.0 | MIT | Wheel METADATA |
| Python / mdurl | 0.1.2 | MIT License | Wheel METADATA |
| Python / meteorjson | 3.13.0 | MPL-2.0 AND (Apache-2.0 OR MIT) | Wheel METADATA |
| Python / mpmath | 1.3.0 | BSD | Wheel METADATA |
| Python / narwhals | 2.31.0 | MIT | Wheel METADATA |
| Python / networkx | 3.7 | BSD-3-Clause | Wheel METADATA |
| Python / numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | Wheel METADATA |
| Python / nvidia-cublas | 13.4.3.11 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-cuda-cccl | 13.3.5.0.6 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-cuda-cupti | 13.2.86 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-cuda-nvrtc | 13.2.86 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-cuda-runtime | 13.2.86 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-cudnn-cu13 | 9.28.1.4 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-cufft | 12.2.0.57 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-cufile | 1.17.1.22 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-cusolver | 12.2.0.11 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-cusparse | 12.7.10.12 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-cusparselt-cu13 | 0.8.1.post1 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-nccl-cu13 | 2.32.3 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-nvjitlink | 13.5.79 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-nvshmem-cu13 | 3.8.0 | UNVERIFIED | backend/uv.lock |
| Python / nvidia-nvtx | 13.2.86 | UNVERIFIED | backend/uv.lock |
| Python / onnxruntime | 1.32.0 | MIT License | Wheel METADATA |
| Python / opentelemetry-api | 1.46.2 | Apache-2.0 | Wheel METADATA |
| Python / ormsgpack | 1.13.1 | Apache-2.0 OR MIT | Wheel METADATA |
| Python / packaging | 26.4 | Apache-2.0 OR BSD-2-Clause | Wheel METADATA |
| Python / pathvalidate | 3.3.1 | MIT License | Wheel METADATA |
| Python / piper-tts | 1.9.2 | GPL-3.0-or-later | Wheel METADATA |
| Python / pluggy | 1.7.0 | MIT | Wheel METADATA |
| Python / portalocker | 4.5.0 | BSD-3-Clause | Wheel METADATA |
| Python / protobuf | 7.37.0 | BSD-3-Clause | Wheel METADATA |
| Python / psutil | 7.2.2 | BSD-3-Clause | Wheel METADATA |
| Python / pycparser | 3.12 | BSD-3-Clause | Wheel METADATA |
| Python / pydantic | 2.14.4 | MIT | Wheel METADATA |
| Python / pydantic-core | 2.50.5 | MIT | Wheel METADATA |
| Python / pydantic-settings | 2.16.4 | MIT | Wheel METADATA |
| Python / pygments | 2.21.0 | BSD-2-Clause | Wheel METADATA |
| Python / pyjwt | 2.15.1 | MIT | Wheel METADATA |
| Python / pymupdf | 2.3 | Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License | Wheel METADATA |
| Python / pymupdf-layout | 2.3 | UNVERIFIED | backend/uv.lock |
| Python / pymupdf4llm | 2.3 | UNVERIFIED | backend/uv.lock |
| Python / pytest | 8.4.2 | MIT | Wheel METADATA |
| Python / python-dotenv | 1.2.4 | BSD-3-Clause | Wheel METADATA |
| Python / python-multipart | 0.0.36 | Apache-2.0 | Wheel METADATA |
| Python / pywin32 | 312 | PSF | Wheel METADATA |
| Python / pyyaml | 6.0.5 | MIT | Wheel METADATA |
| Python / qdrant-client | 1.20.1 | Apache-2.0 | Wheel METADATA |
| Python / referencing | 0.37.0 | MIT | Wheel METADATA |
| Python / regex | 2026.12.10 | Apache-2.0 AND CNRI-Python | Wheel METADATA |
| Python / requests | 2.34.2 | Apache-2.0 | Wheel METADATA |
| Python / requests-toolbelt | 1.0.0 | Apache 2.0 | Wheel METADATA |
| Python / rich | 15.0.0 | MIT | Wheel METADATA |
| Python / rpds-py | 2026.9.1 | MIT | Wheel METADATA |
| Python / ruff | 0.17.8 | MIT | Wheel METADATA |
| Python / safetensors | 0.8.0 | Apache Software License | Wheel METADATA |
| Python / scikit-learn | 1.10.0 | BSD-3-Clause | Wheel METADATA |
| Python / scipy | 1.18.1 | BSD License | Wheel METADATA |
| Python / sentence-transformers | 6.3.0 | Apache-2.0 | Wheel METADATA |
| Python / setuptools | 84.2.1 | MIT | Wheel METADATA |
| Python / shellingham | 1.5.4 | ISC License | Wheel METADATA |
| Python / sniffio | 1.3.1 | MIT OR Apache-2.0 | Wheel METADATA |
| Python / sse-starlette | 4.0.1 | BSD-3-Clause | Wheel METADATA |
| Python / starlette | 1.10.0 | BSD-3-Clause | Wheel METADATA |
| Python / sympy | 1.14.0 | BSD | Wheel METADATA |
| Python / tabulate | 0.10.0 | MIT | Wheel METADATA |
| Python / tenacity | 9.2.1 | Apache-2.0 | Wheel METADATA |
| Python / threadpoolctl | 3.8.0 | BSD-3-Clause | Wheel METADATA |
| Python / tokenizers | 0.23.3 | Apache Software License | Wheel METADATA |
| Python / tomlkit | 0.15.3 | MIT | Wheel METADATA |
| Python / torch | 2.16.0 | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib | Wheel METADATA |
| Python / tqdm | 4.70.2 | MPL-2.0 AND MIT | Wheel METADATA |
| Python / transformers | 5.27.1 | Apache 2.0 License | Wheel METADATA |
| Python / triton | 3.9.0 | UNVERIFIED | backend/uv.lock |
| Python / truststore | 0.10.5 | MIT | Wheel METADATA |
| Python / typer | 0.29.4 | MIT | Wheel METADATA |
| Python / typing-extensions | 4.16.0 | PSF-2.0 | Wheel METADATA |
| Python / typing-inspection | 0.4.5 | MIT | Wheel METADATA |
| Python / urllib3 | 2.8.1 | MIT | Wheel METADATA |
| Python / uuid-utils | 1.3.0 | BSD-3-Clause | Wheel METADATA |
| Python / uvicorn | 0.58.0 | BSD-3-Clause | Wheel METADATA |
| Python / uvloop | 0.24.0 | UNVERIFIED | backend/uv.lock |
| Python / watchfiles | 1.3.0 | MIT | Wheel METADATA |
| Python / websockets | 17.4 | BSD-3-Clause | Wheel METADATA |
| Python / xxhash | 4.1.0 | BSD-2-Clause | Wheel METADATA |
| Python / zstandard | 0.26.0 | BSD-3-Clause | Wheel METADATA |
| npm / @adobe/css-tools | 4.5.0 | MIT | Installed package.json |
| npm / @babel/code-frame | 7.29.17 | MIT | Installed package.json |
| npm / @babel/compat-data | 7.29.17 | MIT | Installed package.json |
| npm / @babel/core | 7.29.19 | MIT | Installed package.json |
| npm / @babel/generator | 7.29.19 | MIT | Installed package.json |
| npm / @babel/helper-compilation-targets | 7.29.17 | MIT | Installed package.json |
| npm / @babel/helper-globals | 7.29.17 | MIT | Installed package.json |
| npm / @babel/helper-module-imports | 7.29.17 | MIT | Installed package.json |
| npm / @babel/helper-module-transforms | 7.29.17 | MIT | Installed package.json |
| npm / @babel/helper-plugin-utils | 7.29.17 | MIT | Installed package.json |
| npm / @babel/helper-string-parser | 7.29.17 | MIT | Installed package.json |
| npm / @babel/helper-validator-identifier | 7.29.17 | MIT | Installed package.json |
| npm / @babel/helper-validator-option | 7.29.17 | MIT | Installed package.json |
| npm / @babel/helpers | 7.29.19 | MIT | Installed package.json |
| npm / @babel/parser | 7.29.19 | MIT | Installed package.json |
| npm / @babel/plugin-transform-react-jsx-self | 7.29.7 | MIT | Installed package.json |
| npm / @babel/plugin-transform-react-jsx-source | 7.29.7 | MIT | Installed package.json |
| npm / @babel/runtime | 7.29.19 | MIT | Installed package.json |
| npm / @babel/template | 7.29.17 | MIT | Installed package.json |
| npm / @babel/traverse | 7.29.18 | MIT | Installed package.json |
| npm / @babel/types | 7.29.18 | MIT | Installed package.json |
| npm / @date-fns/tz | 1.5.0 | MIT | Installed package.json |
| npm / @dual-bundle/import-meta-resolve | 4.2.1 | MIT | Installed package.json |
| npm / @emnapi/core | 1.11.1 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @emnapi/runtime | 1.11.1 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @emnapi/wasi-threads | 1.2.2 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @eslint-community/eslint-utils | 4.10.1 | MIT | Installed package.json |
| npm / @eslint-community/regexpp | 4.12.4 | MIT | Installed package.json |
| npm / @eslint/config-array | 0.21.2 | Apache-2.0 | Installed package.json |
| npm / @eslint/config-helpers | 0.4.2 | Apache-2.0 | Installed package.json |
| npm / @eslint/core | 0.17.0 | Apache-2.0 | Installed package.json |
| npm / @eslint/eslintrc | 3.3.7 | MIT | Installed package.json |
| npm / @eslint/js | 9.39.5 | MIT | Installed package.json |
| npm / @eslint/object-schema | 2.1.7 | Apache-2.0 | Installed package.json |
| npm / @eslint/plugin-kit | 0.4.1 | Apache-2.0 | Installed package.json |
| npm / @floating-ui/core | 1.8.0 | MIT | Installed package.json |
| npm / @floating-ui/dom | 1.8.0 | MIT | Installed package.json |
| npm / @floating-ui/react-dom | 2.1.9 | MIT | Installed package.json |
| npm / @floating-ui/utils | 0.2.12 | MIT | Installed package.json |
| npm / @fontsource-variable/inter | 5.3.2 | OFL-1.1 | Installed package.json |
| npm / @fontsource-variable/jetbrains-mono | 5.3.1 | OFL-1.1 | Installed package.json |
| npm / @fontsource-variable/noto-sans-devanagari | 5.3.2 | OFL-1.1 | Installed package.json |
| npm / @hookform/resolvers | 5.9.2 | MIT | Installed package.json |
| npm / @humanfs/core | 0.19.2 | Apache-2.0 | Installed package.json |
| npm / @humanfs/node | 0.16.8 | Apache-2.0 | Installed package.json |
| npm / @humanfs/types | 0.15.0 | Apache-2.0 | Installed package.json |
| npm / @humanwhocodes/module-importer | 1.0.1 | Apache-2.0 | Installed package.json |
| npm / @humanwhocodes/retry | 0.4.3 | Apache-2.0 | Installed package.json |
| npm / @isaacs/nonrecursive-glob-match | 1.1.0 | BlueOak-1.0.0 | Installed package.json |
| npm / @jridgewell/gen-mapping | 0.3.13 | MIT | Installed package.json |
| npm / @jridgewell/remapping | 2.3.5 | MIT | Installed package.json |
| npm / @jridgewell/resolve-uri | 3.1.3 | MIT | Installed package.json |
| npm / @jridgewell/sourcemap-codec | 1.6.0 | MIT | Installed package.json |
| npm / @jridgewell/trace-mapping | 0.3.31 | MIT | Installed package.json |
| npm / @napi-rs/wasm-runtime | 1.1.6 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @oxc-project/types | 0.139.0 | MIT | Installed package.json |
| npm / @pkgr/core | 0.3.6 | MIT | Installed package.json |
| npm / @radix-ui/react-accordion | 1.3.4 | MIT | Installed package.json |
| npm / @radix-ui/react-alert-dialog | 1.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-arrow | 1.1.20 | MIT | Installed package.json |
| npm / @radix-ui/react-aspect-ratio | 1.2.3 | MIT | Installed package.json |
| npm / @radix-ui/react-avatar | 1.3.4 | MIT | Installed package.json |
| npm / @radix-ui/react-checkbox | 1.4.4 | MIT | Installed package.json |
| npm / @radix-ui/react-collapsible | 1.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-collection | 1.2.3 | MIT | Installed package.json |
| npm / @radix-ui/react-compose-refs | 1.1.7 | MIT | Installed package.json |
| npm / @radix-ui/react-context-menu | 2.4.4 | MIT | Installed package.json |
| npm / @radix-ui/react-context | 1.3.2 | MIT | Installed package.json |
| npm / @radix-ui/react-dialog | 1.3.4 | MIT | Installed package.json |
| npm / @radix-ui/react-direction | 1.2.2 | MIT | Installed package.json |
| npm / @radix-ui/react-dismissable-layer | 1.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-dropdown-menu | 2.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-focus-guards | 1.2.2 | MIT | Installed package.json |
| npm / @radix-ui/react-focus-scope | 1.3.4 | MIT | Installed package.json |
| npm / @radix-ui/react-hover-card | 1.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-id | 1.1.6 | MIT | Installed package.json |
| npm / @radix-ui/react-label | 2.1.20 | MIT | Installed package.json |
| npm / @radix-ui/react-menu | 2.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-menubar | 1.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-navigation-menu | 1.4.4 | MIT | Installed package.json |
| npm / @radix-ui/react-popover | 1.3.4 | MIT | Installed package.json |
| npm / @radix-ui/react-popper | 1.4.3 | MIT | Installed package.json |
| npm / @radix-ui/react-portal | 1.2.3 | MIT | Installed package.json |
| npm / @radix-ui/react-presence | 1.1.13 | MIT | Installed package.json |
| npm / @radix-ui/react-primitive | 2.2.3 | MIT | Installed package.json |
| npm / @radix-ui/react-progress | 1.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-radio-group | 1.5.4 | MIT | Installed package.json |
| npm / @radix-ui/react-roving-focus | 1.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-scroll-area | 1.4.3 | MIT | Installed package.json |
| npm / @radix-ui/react-select | 2.4.4 | MIT | Installed package.json |
| npm / @radix-ui/react-separator | 1.2.3 | MIT | Installed package.json |
| npm / @radix-ui/react-slider | 1.6.4 | MIT | Installed package.json |
| npm / @radix-ui/react-slot | 1.5.3 | MIT | Installed package.json |
| npm / @radix-ui/react-switch | 1.4.4 | MIT | Installed package.json |
| npm / @radix-ui/react-tabs | 1.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-toggle-group | 1.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-toggle | 1.2.4 | MIT | Installed package.json |
| npm / @radix-ui/react-tooltip | 1.4.4 | MIT | Installed package.json |
| npm / @radix-ui/react-use-callback-ref | 1.1.7 | MIT | Installed package.json |
| npm / @radix-ui/react-use-controllable-state | 1.3.3 | MIT | Installed package.json |
| npm / @radix-ui/react-use-effect-event | 0.0.7 | MIT | Installed package.json |
| npm / @radix-ui/react-use-is-hydrated | 0.1.5 | MIT | Installed package.json |
| npm / @radix-ui/react-use-layout-effect | 1.1.6 | MIT | Installed package.json |
| npm / @radix-ui/react-use-previous | 1.1.6 | MIT | Installed package.json |
| npm / @radix-ui/react-use-size | 1.1.7 | MIT | Installed package.json |
| npm / @radix-ui/react-visually-hidden | 1.2.16 | MIT | Installed package.json |
| npm / @radix-ui/utils | 0.0.5 | MIT | Installed package.json |
| npm / @rolldown/binding-android-arm64 | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-darwin-arm64 | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-darwin-x64 | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-freebsd-x64 | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-linux-arm-gnueabihf | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-linux-arm64-gnu | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-linux-arm64-musl | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-linux-ppc64-gnu | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-linux-s390x-gnu | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-linux-x64-gnu | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-linux-x64-musl | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-openharmony-arm64 | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-wasm32-wasi | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-win32-arm64-msvc | 1.1.8 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @rolldown/binding-win32-x64-msvc | 1.1.8 | MIT | Installed package.json |
| npm / @rolldown/pluginutils | 1.0.0-rc.3 | MIT | Installed package.json |
| npm / @rolldown/pluginutils | 1.1.2 | MIT | Installed package.json |
| npm / @standard-schema/spec | 1.1.0 | MIT | Installed package.json |
| npm / @standard-schema/utils | 0.3.0 | MIT | Installed package.json |
| npm / @tabby_ai/hijri-converter | 1.0.5 | MIT | Installed package.json |
| npm / @tailwindcss/node | 4.3.5 | MIT | Installed package.json |
| npm / @tailwindcss/oxide-android-arm64 | 4.3.5 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @tailwindcss/oxide-darwin-arm64 | 4.3.5 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @tailwindcss/oxide-darwin-x64 | 4.3.5 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @tailwindcss/oxide-freebsd-x64 | 4.3.5 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @tailwindcss/oxide-linux-arm-gnueabihf | 4.3.5 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @tailwindcss/oxide-linux-arm64-gnu | 4.3.5 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @tailwindcss/oxide-linux-arm64-musl | 4.3.5 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @tailwindcss/oxide-linux-x64-gnu | 4.3.5 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @tailwindcss/oxide-linux-x64-musl | 4.3.5 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @tailwindcss/oxide-wasm32-wasi | 4.3.5 | MIT | Installed package.json |
| npm / @tailwindcss/oxide-win32-arm64-msvc | 4.3.5 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @tailwindcss/oxide-win32-x64-msvc | 4.3.5 | MIT | Installed package.json |
| npm / @tailwindcss/oxide | 4.3.5 | MIT | Installed package.json |
| npm / @tailwindcss/vite | 4.3.5 | MIT | Installed package.json |
| npm / @tanstack/history | 1.162.5 | MIT | Installed package.json |
| npm / @tanstack/query-core | 5.108.7 | MIT | Installed package.json |
| npm / @tanstack/react-query | 5.108.7 | MIT | Installed package.json |
| npm / @tanstack/react-router | 1.170.42 | MIT | Installed package.json |
| npm / @tanstack/react-store | 0.11.4 | MIT | Installed package.json |
| npm / @tanstack/router-core | 1.171.35 | MIT | Installed package.json |
| npm / @tanstack/router-generator | 1.167.41 | MIT | Installed package.json |
| npm / @tanstack/router-plugin | 1.168.43 | MIT | Installed package.json |
| npm / @tanstack/router-utils | 1.162.3 | MIT | Installed package.json |
| npm / @tanstack/store | 0.11.3 | MIT | Installed package.json |
| npm / @tanstack/virtual-file-routes | 1.162.0 | MIT | Installed package.json |
| npm / @testing-library/dom | 10.4.2 | MIT | Installed package.json |
| npm / @testing-library/jest-dom | 6.10.0 | MIT | Installed package.json |
| npm / @testing-library/react | 16.3.3 | MIT | Installed package.json |
| npm / @tootallnate/once | 2.0.1 | MIT | Installed package.json |
| npm / @tybys/wasm-util | 0.10.5 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / @types/aria-query | 5.0.4 | MIT | Installed package.json |
| npm / @types/babel__core | 7.20.5 | MIT | Installed package.json |
| npm / @types/babel__generator | 7.27.1 | MIT | Installed package.json |
| npm / @types/babel__template | 7.4.4 | MIT | Installed package.json |
| npm / @types/babel__traverse | 7.28.0 | MIT | Installed package.json |
| npm / @types/chai | 5.2.3 | MIT | Installed package.json |
| npm / @types/d3-array | 3.2.2 | MIT | Installed package.json |
| npm / @types/d3-color | 3.1.3 | MIT | Installed package.json |
| npm / @types/d3-ease | 3.0.2 | MIT | Installed package.json |
| npm / @types/d3-interpolate | 3.0.4 | MIT | Installed package.json |
| npm / @types/d3-path | 3.1.1 | MIT | Installed package.json |
| npm / @types/d3-scale | 4.0.9 | MIT | Installed package.json |
| npm / @types/d3-shape | 3.2.0 | MIT | Installed package.json |
| npm / @types/d3-time | 3.0.4 | MIT | Installed package.json |
| npm / @types/d3-timer | 3.0.2 | MIT | Installed package.json |
| npm / @types/deep-eql | 4.0.2 | MIT | Installed package.json |
| npm / @types/estree | 1.0.11 | MIT | Installed package.json |
| npm / @types/json-schema | 7.0.15 | MIT | Installed package.json |
| npm / @types/node | 22.20.8 | MIT | Installed package.json |
| npm / @types/react-dom | 19.3.0 | MIT | Installed package.json |
| npm / @types/react | 19.3.4 | MIT | Installed package.json |
| npm / @typescript-eslint/eslint-plugin | 8.76.0 | MIT | Installed package.json |
| npm / @typescript-eslint/parser | 8.76.0 | MIT | Installed package.json |
| npm / @typescript-eslint/project-service | 8.76.0 | MIT | Installed package.json |
| npm / @typescript-eslint/scope-manager | 8.76.0 | MIT | Installed package.json |
| npm / @typescript-eslint/tsconfig-utils | 8.76.0 | MIT | Installed package.json |
| npm / @typescript-eslint/type-utils | 8.76.0 | MIT | Installed package.json |
| npm / @typescript-eslint/types | 8.76.0 | MIT | Installed package.json |
| npm / @typescript-eslint/typescript-estree | 8.76.0 | MIT | Installed package.json |
| npm / @typescript-eslint/utils | 8.76.0 | MIT | Installed package.json |
| npm / @typescript-eslint/visitor-keys | 8.76.0 | MIT | Installed package.json |
| npm / @vitejs/plugin-react | 5.2.0 | MIT | Installed package.json |
| npm / @vitest/expect | 4.1.12 | MIT | Installed package.json |
| npm / @vitest/mocker | 4.1.12 | MIT | Installed package.json |
| npm / @vitest/pretty-format | 4.1.12 | MIT | Installed package.json |
| npm / @vitest/runner | 4.1.12 | MIT | Installed package.json |
| npm / @vitest/snapshot | 4.1.12 | MIT | Installed package.json |
| npm / @vitest/spy | 4.1.12 | MIT | Installed package.json |
| npm / @vitest/utils | 4.1.12 | MIT | Installed package.json |
| npm / abab | 2.0.6 | BSD-3-Clause | Installed package.json |
| npm / acorn-globals | 7.0.1 | MIT | Installed package.json |
| npm / acorn-jsx | 5.3.2 | MIT | Installed package.json |
| npm / acorn-walk | 8.3.5 | MIT | Installed package.json |
| npm / acorn | 8.19.2 | MIT | Installed package.json |
| npm / agent-base | 6.0.2 | MIT | Installed package.json |
| npm / ajv | 6.15.0 | MIT | Installed package.json |
| npm / ansi-regex | 5.0.1 | MIT | Installed package.json |
| npm / ansi-styles | 4.3.0 | MIT | Installed package.json |
| npm / ansi-styles | 5.2.0 | MIT | Installed package.json |
| npm / ansis | 4.5.1 | ISC | Installed package.json |
| npm / argparse | 2.0.1 | Python-2.0 | Installed package.json |
| npm / aria-query | 5.3.0 | Apache-2.0 | Installed package.json |
| npm / aria-query | 5.3.2 | Apache-2.0 | Installed package.json |
| npm / assertion-error | 2.0.1 | MIT | Installed package.json |
| npm / asynckit | 0.4.0 | MIT | Installed package.json |
| npm / babel-dead-code-elimination | 1.0.12 | MIT | Installed package.json |
| npm / balanced-match | 1.0.2 | MIT | Installed package.json |
| npm / balanced-match | 4.0.4 | MIT | Installed package.json |
| npm / baseline-browser-mapping | 2.11.44 | Apache-2.0 | Installed package.json |
| npm / brace-expansion | 1.1.22 | MIT | Installed package.json |
| npm / brace-expansion | 5.1.4 | MIT | Installed package.json |
| npm / browserslist | 4.29.6 | MIT | Installed package.json |
| npm / call-bind-apply-helpers | 1.0.2 | MIT | Installed package.json |
| npm / callsites | 3.1.0 | MIT | Installed package.json |
| npm / caniuse-lite | 1.0.30001833 | CC-BY-4.0 | Installed package.json |
| npm / chai | 6.3.0 | MIT | Installed package.json |
| npm / chalk | 4.1.2 | MIT | Installed package.json |
| npm / chokidar | 5.0.0 | MIT | Installed package.json |
| npm / class-variance-authority | 0.7.1 | Apache-2.0 | Installed package.json |
| npm / clsx | 2.1.1 | MIT | Installed package.json |
| npm / cmdk | 1.1.1 | MIT | Installed package.json |
| npm / color-convert | 2.0.1 | MIT | Installed package.json |
| npm / color-name | 1.1.4 | MIT | Installed package.json |
| npm / combined-stream | 1.0.8 | MIT | Installed package.json |
| npm / concat-map | 0.0.1 | MIT | Installed package.json |
| npm / convert-source-map | 2.0.0 | MIT | Installed package.json |
| npm / cookie-es | 3.1.1 | MIT | Installed package.json |
| npm / cross-spawn | 7.1.2 | MIT | Installed package.json |
| npm / css.escape | 1.5.1 | MIT | Installed package.json |
| npm / cssom | 0.3.8 | MIT | Installed package.json |
| npm / cssom | 0.5.0 | MIT | Installed package.json |
| npm / cssstyle | 2.3.0 | MIT | Installed package.json |
| npm / csstype | 3.2.4 | MIT | Installed package.json |
| npm / d3-array | 3.2.5 | ISC | Installed package.json |
| npm / d3-color | 3.1.1 | ISC | Installed package.json |
| npm / d3-ease | 3.0.2 | BSD-3-Clause | Installed package.json |
| npm / d3-format | 3.1.3 | ISC | Installed package.json |
| npm / d3-interpolate | 3.0.2 | ISC | Installed package.json |
| npm / d3-path | 3.1.1 | ISC | Installed package.json |
| npm / d3-scale | 4.0.3 | ISC | Installed package.json |
| npm / d3-shape | 3.2.1 | ISC | Installed package.json |
| npm / d3-time-format | 4.1.1 | ISC | Installed package.json |
| npm / d3-time | 3.1.1 | ISC | Installed package.json |
| npm / d3-timer | 3.0.2 | ISC | Installed package.json |
| npm / data-urls | 3.0.2 | MIT | Installed package.json |
| npm / date-fns-jalali | 4.1.0-0 | MIT | Installed package.json |
| npm / date-fns | 4.4.0 | MIT | Installed package.json |
| npm / debug | 4.4.3 | MIT | Installed package.json |
| npm / decimal.js-light | 2.5.1 | MIT | Installed package.json |
| npm / decimal.js | 10.6.0 | MIT | Installed package.json |
| npm / deep-is | 0.1.4 | MIT | Installed package.json |
| npm / delayed-stream | 1.0.0 | MIT | Installed package.json |
| npm / dequal | 2.0.3 | MIT | Installed package.json |
| npm / detect-libc | 2.1.2 | Apache-2.0 | Installed package.json |
| npm / detect-node-es | 1.1.0 | MIT | Installed package.json |
| npm / diff | 8.0.4 | BSD-3-Clause | Installed package.json |
| npm / dom-accessibility-api | 0.5.16 | MIT | Installed package.json |
| npm / dom-accessibility-api | 0.6.3 | MIT | Installed package.json |
| npm / dom-helpers | 5.2.1 | MIT | Installed package.json |
| npm / domexception | 4.0.0 | MIT | Installed package.json |
| npm / dunder-proto | 1.0.1 | MIT | Installed package.json |
| npm / electron-to-chromium | 1.5.507 | ISC | Installed package.json |
| npm / embla-carousel-react | 8.6.0 | MIT | Installed package.json |
| npm / embla-carousel-reactive-utils | 8.6.0 | MIT | Installed package.json |
| npm / embla-carousel | 8.6.0 | MIT | Installed package.json |
| npm / enhanced-resolve | 5.27.2 | MIT | Installed package.json |
| npm / entities | 6.0.1 | BSD-2-Clause | Installed package.json |
| npm / es-define-property | 1.0.1 | MIT | Installed package.json |
| npm / es-errors | 1.3.0 | MIT | Installed package.json |
| npm / es-module-lexer | 2.3.2 | MIT | Installed package.json |
| npm / es-object-atoms | 1.1.2 | MIT | Installed package.json |
| npm / es-set-tostringtag | 2.1.0 | MIT | Installed package.json |
| npm / escalade | 3.2.0 | MIT | Installed package.json |
| npm / escape-string-regexp | 4.0.0 | MIT | Installed package.json |
| npm / escodegen | 2.1.0 | BSD-2-Clause | Installed package.json |
| npm / eslint-config-prettier | 10.2.0 | MIT | Installed package.json |
| npm / eslint-plugin-prettier | 5.5.7 | MIT | Installed package.json |
| npm / eslint-plugin-react-hooks | 5.2.0 | MIT | Installed package.json |
| npm / eslint-plugin-react-refresh | 0.4.26 | MIT | Installed package.json |
| npm / eslint-scope | 8.4.0 | BSD-2-Clause | Installed package.json |
| npm / eslint-visitor-keys | 3.4.3 | Apache-2.0 | Installed package.json |
| npm / eslint-visitor-keys | 4.2.1 | Apache-2.0 | Installed package.json |
| npm / eslint-visitor-keys | 5.0.1 | Apache-2.0 | Installed package.json |
| npm / eslint | 9.39.5 | MIT | Installed package.json |
| npm / espree | 10.4.0 | BSD-2-Clause | Installed package.json |
| npm / esprima | 4.0.1 | BSD-2-Clause | Installed package.json |
| npm / esquery | 1.7.0 | BSD-3-Clause | Installed package.json |
| npm / esrecurse | 4.3.0 | BSD-2-Clause | Installed package.json |
| npm / estraverse | 5.3.0 | BSD-2-Clause | Installed package.json |
| npm / estree-walker | 3.0.3 | MIT | Installed package.json |
| npm / esutils | 2.0.3 | BSD-2-Clause | Installed package.json |
| npm / eventemitter3 | 4.0.7 | MIT | Installed package.json |
| npm / expect-type | 1.4.0 | Apache-2.0 | Installed package.json |
| npm / fast-deep-equal | 3.1.3 | MIT | Installed package.json |
| npm / fast-diff | 1.3.0 | Apache-2.0 | Installed package.json |
| npm / fast-equals | 5.4.8 | MIT | Installed package.json |
| npm / fast-json-stable-stringify | 2.1.0 | MIT | Installed package.json |
| npm / fast-levenshtein | 2.0.6 | MIT | Installed package.json |
| npm / fdir | 6.5.0 | MIT | Installed package.json |
| npm / file-entry-cache | 8.0.0 | MIT | Installed package.json |
| npm / find-up | 5.0.0 | MIT | Installed package.json |
| npm / flat-cache | 4.0.1 | MIT | Installed package.json |
| npm / flatted | 3.6.1 | ISC | Installed package.json |
| npm / form-data | 4.0.7 | MIT | Installed package.json |
| npm / fsevents | 2.3.3 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / function-bind | 1.1.2 | MIT | Installed package.json |
| npm / gensync | 1.0.0-beta.2 | MIT | Installed package.json |
| npm / get-intrinsic | 1.3.0 | MIT | Installed package.json |
| npm / get-nonce | 1.0.1 | MIT | Installed package.json |
| npm / get-proto | 1.0.1 | MIT | Installed package.json |
| npm / glob-parent | 6.0.2 | ISC | Installed package.json |
| npm / globals | 14.0.0 | MIT | Installed package.json |
| npm / globals | 15.15.0 | MIT | Installed package.json |
| npm / globrex | 0.1.2 | MIT | Installed package.json |
| npm / gopd | 1.2.0 | MIT | Installed package.json |
| npm / graceful-fs | 4.2.12 | BlueOak-1.0.0 | Installed package.json |
| npm / has-flag | 4.0.0 | MIT | Installed package.json |
| npm / has-symbols | 1.1.0 | MIT | Installed package.json |
| npm / has-tostringtag | 1.0.2 | MIT | Installed package.json |
| npm / hasown | 2.0.4 | MIT | Installed package.json |
| npm / html-encoding-sniffer | 3.0.0 | MIT | Installed package.json |
| npm / http-proxy-agent | 5.0.0 | MIT | Installed package.json |
| npm / https-proxy-agent | 5.0.1 | MIT | Installed package.json |
| npm / iconv-lite | 0.6.3 | MIT | Installed package.json |
| npm / ignore | 5.3.2 | MIT | Installed package.json |
| npm / ignore | 7.0.18 | MIT | Installed package.json |
| npm / import-fresh | 3.3.1 | MIT | Installed package.json |
| npm / imurmurhash | 0.1.4 | MIT | Installed package.json |
| npm / indent-string | 4.0.0 | MIT | Installed package.json |
| npm / input-otp | 1.5.0 | MIT | Installed package.json |
| npm / internmap | 2.0.3 | ISC | Installed package.json |
| npm / is-extglob | 2.1.1 | MIT | Installed package.json |
| npm / is-glob | 4.0.3 | MIT | Installed package.json |
| npm / is-potential-custom-element-name | 1.0.1 | MIT | Installed package.json |
| npm / isbot | 5.2.5 | Unlicense | Installed package.json |
| npm / isexe | 2.0.0 | ISC | Installed package.json |
| npm / jiti | 2.7.0 | MIT | Installed package.json |
| npm / js-tokens | 4.0.0 | MIT | Installed package.json |
| npm / js-yaml | 4.3.3 | MIT | Installed package.json |
| npm / jsdom | 20.0.3 | MIT | Installed package.json |
| npm / jsesc | 3.1.0 | MIT | Installed package.json |
| npm / json-buffer | 3.0.1 | MIT | Installed package.json |
| npm / json-schema-traverse | 0.4.1 | MIT | Installed package.json |
| npm / json-stable-stringify-without-jsonify | 1.0.1 | MIT | Installed package.json |
| npm / json5 | 2.2.3 | MIT | Installed package.json |
| npm / keyv | 4.5.4 | MIT | Installed package.json |
| npm / levn | 0.4.1 | MIT | Installed package.json |
| npm / lightningcss-android-arm64 | 1.33.0 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / lightningcss-darwin-arm64 | 1.33.0 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / lightningcss-darwin-x64 | 1.33.0 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / lightningcss-freebsd-x64 | 1.33.0 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / lightningcss-linux-arm-gnueabihf | 1.33.0 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / lightningcss-linux-arm64-gnu | 1.33.0 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / lightningcss-linux-arm64-musl | 1.33.0 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / lightningcss-linux-x64-gnu | 1.33.0 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / lightningcss-linux-x64-musl | 1.33.0 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / lightningcss-win32-arm64-msvc | 1.33.0 | UNVERIFIED | frontend/pnpm-lock.yaml |
| npm / lightningcss-win32-x64-msvc | 1.33.0 | MPL-2.0 | Installed package.json |
| npm / lightningcss | 1.33.0 | MPL-2.0 | Installed package.json |
| npm / locate-path | 6.0.0 | MIT | Installed package.json |
| npm / lodash.merge | 4.6.2 | MIT | Installed package.json |
| npm / lodash | 4.18.1 | MIT | Installed package.json |
| npm / loose-envify | 1.4.0 | MIT | Installed package.json |
| npm / lru-cache | 5.1.1 | ISC | Installed package.json |
| npm / lucide-react | 0.575.0 | ISC | Installed package.json |
| npm / lz-string | 1.5.0 | MIT | Installed package.json |
| npm / magic-string | 0.30.21 | MIT | Installed package.json |
| npm / magic-string | 1.5.0 | MIT | Installed package.json |
| npm / math-intrinsics | 1.1.0 | MIT | Installed package.json |
| npm / mime-db | 1.52.0 | MIT | Installed package.json |
| npm / mime-types | 2.1.35 | MIT | Installed package.json |
| npm / min-indent | 1.0.1 | MIT | Installed package.json |
| npm / minimatch | 11.0.13 | BlueOak-1.0.0 | Installed package.json |
| npm / minimatch | 3.1.5 | ISC | Installed package.json |
| npm / ms | 2.1.3 | MIT | Installed package.json |
| npm / nanoid | 3.3.20 | MIT | Installed package.json |
| npm / natural-compare | 1.4.0 | MIT | Installed package.json |
| npm / node-releases | 2.0.69 | MIT | Installed package.json |
| npm / nwsapi | 2.2.28 | MIT | Installed package.json |
| npm / object-assign | 4.1.1 | MIT | Installed package.json |
| npm / obug | 2.2.1 | MIT | Installed package.json |
| npm / optionator | 0.9.4 | MIT | Installed package.json |
| npm / p-limit | 3.1.0 | MIT | Installed package.json |
| npm / p-locate | 5.0.0 | MIT | Installed package.json |
| npm / parent-module | 1.0.1 | MIT | Installed package.json |
| npm / parse5 | 7.3.0 | MIT | Installed package.json |
| npm / path-exists | 4.0.0 | MIT | Installed package.json |
| npm / path-key | 3.1.1 | MIT | Installed package.json |
| npm / pathe | 2.0.3 | MIT | Installed package.json |
| npm / picocolors | 1.1.1 | ISC | Installed package.json |
| npm / picomatch | 4.0.7 | MIT | Installed package.json |
| npm / postcss | 8.5.35 | MIT | Installed package.json |
| npm / prelude-ls | 1.2.1 | MIT | Installed package.json |
| npm / prettier-linter-helpers | 1.0.1 | MIT | Installed package.json |
| npm / prettier | 3.10.3 | MIT | Installed package.json |
| npm / pretty-format | 27.5.1 | MIT | Installed package.json |
| npm / prop-types | 15.8.1 | MIT | Installed package.json |
| npm / psl | 1.15.0 | MIT | Installed package.json |
| npm / punycode | 2.3.1 | MIT | Installed package.json |
| npm / querystringify | 2.2.0 | MIT | Installed package.json |
| npm / react-day-picker | 9.14.0 | MIT | Installed package.json |
| npm / react-dom | 19.3.1 | MIT | Installed package.json |
| npm / react-hook-form | 7.93.0 | MIT | Installed package.json |
| npm / react-is | 16.13.1 | MIT | Installed package.json |
| npm / react-is | 17.0.2 | MIT | Installed package.json |
| npm / react-is | 18.3.1 | MIT | Installed package.json |
| npm / react-refresh | 0.18.0 | MIT | Installed package.json |
| npm / react-remove-scroll-bar | 2.3.9 | MIT | Installed package.json |
| npm / react-remove-scroll | 2.7.2 | MIT | Installed package.json |
| npm / react-resizable-panels | 4.27.3 | MIT | Installed package.json |
| npm / react-smooth | 4.0.4 | MIT | Installed package.json |
| npm / react-style-singleton | 2.2.3 | MIT | Installed package.json |
| npm / react-transition-group | 4.4.5 | BSD-3-Clause | Installed package.json |
| npm / react | 19.3.1 | MIT | Installed package.json |
| npm / readdirp | 5.1.1 | MIT | Installed package.json |
| npm / recharts-scale | 0.4.5 | MIT | Installed package.json |
| npm / recharts | 2.15.4 | MIT | Installed package.json |
| npm / redent | 3.0.0 | MIT | Installed package.json |
| npm / requires-port | 1.0.0 | MIT | Installed package.json |
| npm / resolve-from | 4.0.0 | MIT | Installed package.json |
| npm / rolldown | 1.1.8 | MIT | Installed package.json |
| npm / safer-buffer | 2.1.2 | MIT | Installed package.json |
| npm / saxes | 6.0.0 | ISC | Installed package.json |
| npm / scheduler | 0.28.0 | MIT | Installed package.json |
| npm / semver | 6.3.2 | ISC | Installed package.json |
| npm / semver | 7.8.6 | ISC | Installed package.json |
| npm / seroval-plugins | 1.9.1 | MIT | Installed package.json |
| npm / seroval | 1.9.4 | MIT | Installed package.json |
| npm / shebang-command | 2.0.0 | MIT | Installed package.json |
| npm / shebang-regex | 3.0.0 | MIT | Installed package.json |
| npm / siginfo | 2.0.0 | ISC | Installed package.json |
| npm / sonner | 2.0.8 | MIT | Installed package.json |
| npm / source-map-js | 1.3.0 | BSD-3-Clause | Installed package.json |
| npm / source-map | 0.6.1 | BSD-3-Clause | Installed package.json |
| npm / stackback | 0.0.2 | MIT | Installed package.json |
| npm / std-env | 4.3.0 | MIT | Installed package.json |
| npm / strip-indent | 3.0.0 | MIT | Installed package.json |
| npm / strip-json-comments | 3.1.1 | MIT | Installed package.json |
| npm / supports-color | 7.2.0 | MIT | Installed package.json |
| npm / symbol-tree | 3.2.4 | MIT | Installed package.json |
| npm / synckit | 0.12.3 | MIT | Installed package.json |
| npm / tailwind-merge | 3.7.3 | MIT | Installed package.json |
| npm / tailwindcss | 4.3.5 | MIT | Installed package.json |
| npm / tapable | 2.3.6 | MIT | Installed package.json |
| npm / tiny-invariant | 1.3.3 | MIT | Installed package.json |
| npm / tinybench | 2.9.0 | MIT | Installed package.json |
| npm / tinyexec | 1.5.1 | MIT | Installed package.json |
| npm / tinyglobby | 0.2.17 | MIT | Installed package.json |
| npm / tinyrainbow | 3.2.1 | MIT | Installed package.json |
| npm / tough-cookie | 4.1.4 | BSD-3-Clause | Installed package.json |
| npm / tr46 | 3.0.0 | MIT | Installed package.json |
| npm / ts-api-utils | 2.5.0 | MIT | Installed package.json |
| npm / tsconfck | 3.1.6 | MIT | Installed package.json |
| npm / tslib | 2.9.1 | 0BSD | Installed package.json |
| npm / tw-animate-css | 1.5.0 | MIT | Installed package.json |
| npm / type-check | 0.4.0 | MIT | Installed package.json |
| npm / typescript-eslint | 8.76.0 | MIT | Installed package.json |
| npm / typescript | 5.9.3 | Apache-2.0 | Installed package.json |
| npm / undici-types | 6.21.0 | MIT | Installed package.json |
| npm / universalify | 0.2.0 | MIT | Installed package.json |
| npm / unplugin | 3.7.0 | MIT | Installed package.json |
| npm / update-browserslist-db | 1.4.0 | MIT | Installed package.json |
| npm / uri-js | 4.4.1 | BSD-2-Clause | Installed package.json |
| npm / url-parse | 1.5.10 | MIT | Installed package.json |
| npm / use-callback-ref | 1.3.3 | MIT | Installed package.json |
| npm / use-sidecar | 1.1.3 | MIT | Installed package.json |
| npm / use-sync-external-store | 1.7.0 | MIT | Installed package.json |
| npm / vaul | 1.1.2 | MIT | Installed package.json |
| npm / victory-vendor | 36.9.2 | MIT AND ISC | Installed package.json |
| npm / vite-tsconfig-paths | 6.1.1 | MIT | Installed package.json |
| npm / vite | 8.1.7 | MIT | Installed package.json |
| npm / vitest | 4.1.12 | MIT | Installed package.json |
| npm / w3c-xmlserializer | 4.0.0 | MIT | Installed package.json |
| npm / webidl-conversions | 7.0.0 | BSD-2-Clause | Installed package.json |
| npm / webpack-virtual-modules | 0.6.2 | MIT | Installed package.json |
| npm / whatwg-encoding | 2.0.0 | MIT | Installed package.json |
| npm / whatwg-mimetype | 3.0.0 | MIT | Installed package.json |
| npm / whatwg-url | 11.0.0 | MIT | Installed package.json |
| npm / which | 2.0.2 | ISC | Installed package.json |
| npm / why-is-node-running | 2.3.0 | MIT | Installed package.json |
| npm / word-wrap | 1.2.5 | MIT | Installed package.json |
| npm / ws | 8.23.2 | MIT | Installed package.json |
| npm / xml-name-validator | 4.0.0 | Apache-2.0 | Installed package.json |
| npm / xmlchars | 2.2.0 | MIT | Installed package.json |
| npm / yallist | 3.1.1 | ISC | Installed package.json |
| npm / yocto-queue | 0.1.0 | MIT | Installed package.json |
| npm / zod | 4.6.7 | MIT | Installed package.json |

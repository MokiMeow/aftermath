# Third-party software and assets

Application dependencies are declared in pyproject.toml and pinned by uv.lock. Video dependencies have their own package-lock.json. Project source is MIT licensed; the notices below retain the rights and terms of their respective authors.

## Runtime software

- Official Python MCP SDK 1.30.0: native Streamable HTTP transport and MCP client/server contracts. Actual local and AgntID-proxied calls have been exercised. The dependency audit replaced the original 1.26.0 pin; no claim is made that package version alone proves integration correctness.
- FastAPI, Pydantic, HTTPX, Uvicorn, Cryptography and Playwright: declared and locked dependencies. Ed25519 operations use the maintained Cryptography library rather than project-specific primitives.
- AgntID customer-hosted runtime: used through the official image and documented native MCP contract. The tested image digest and setup are in PROTECTED_SETUP.md and LIVE_RUNTIME_REPORT.md. AgntID is a separate vendor product; this project does not redistribute its private service implementation.
- Official Codex CLI: an optional external model client, installed separately from the Python distribution. The existing launcher was tested with the Windows npm installation layout. Account details are not part of the public evaluation report.
- BYOK compatible API adapter: project code using the existing HTTPX dependency. It requires a Chat Completions endpoint supporting strict JSON-schema responses. Its transport tests use owned doubles; no additional provider SDK or local model is bundled, and no external BYOK inference is claimed.

## Interface assets

IBM Plex Sans is self-hosted under `aftermath/static/fonts`. Source: [Google Fonts](https://github.com/google/fonts/tree/main/ofl/ibmplexsans). The SIL Open Font License is preserved in `OFL.txt`. Font SHA-256: `3b031aa4216174205bd8471f88a49b91f093169e9e87bd5262242bc5967fe2e3`.

Phosphor icons are self-hosted under `aftermath/static/icons`. Source: [Phosphor Core](https://github.com/phosphor-icons/core). Its MIT license and copyright notice are preserved in that directory's `LICENSE` file.

The landing illustration was created for Aftermath. It explains the product visually and is not a screenshot or execution receipt.

The supplied shadcnblocks reference pages informed general interaction patterns. Pro component source was not copied or redistributed. The product interface is an original implementation.

## Video and audio

The film source uses Remotion. Its license applies separately from this project's MIT license. The individual project uses the applicable free license path; commercial reuse must satisfy [Remotion's current license](https://www.remotion.dev/docs/license).

Original music and sound-effect files use their provider's media license and stay outside Git. Private license receipts identify the selected assets. A finished film may contain licensed mixed audio, but the repository must not distribute the original track as a reusable asset.

The revised film uses Microsoft's Ava online speech voice through the edge-tts 7.3.1 client. Narration and captions are project content. The speech client is separate from the recovery application and does not install a local voice model. The earlier recording used a Windows system voice.

The V3 film contains narration only, with no music or sound effects. Its encoded audio was compared with the source narration at 48 kHz. Earlier cuts used **Deep Urban** by **Eugenio Mininni** and **Swish Swed** by **Arulo**, obtained from [Mixkit](https://mixkit.co/free-stock-music/tech-house/) under the [Mixkit Stock Music Free License](https://mixkit.co/license/#musicFree). Their source audio and license receipts stay in the local production folder. Retaining these historical notices does not state that either track is present in V3.

## Audit tooling and research references

Semgrep CE, jq and cloned rule repositories are audit tools, not runtime dependencies. Their binaries, caches and cloned repositories are excluded from application distribution. Scan outputs identify the exact rules and any partial coverage.

No source was copied from the AgntID scanner, Harness, AP2, AgentDojo or another recovery product. Prior art informed the scope and evaluation. The owner-supplied master handoff is retained privately as an engineering specification; the project license does not relicense third-party reference material.

# Submit Gridfinity Workshop to the public ChatGPT Plugin Directory

## Package identity

- Display name: Gridfinity Workshop
- Package ID: `gridfinity-workshop`
- Category: Productivity
- Format: portable Agent Plugins manifest, one bundled skill, no MCP server or lifecycle hooks.
- Execution: Desktop only (`requires_local_executor: true`). Full CAD requires a compatible local runtime. Verified development/test environment: Linux x86_64. Other operating systems require compatible manually configured dependencies and have not received an end-to-end desktop client test.
- Publisher metadata: Salahudean Tohmeh, matching the repository's maintainer name. The verified identity chosen in the developer portal determines the public publisher name.
- Public URLs: [project](https://github.com/Dr1zak/gridfinity-workshop-codex), [support](https://github.com/Dr1zak/gridfinity-workshop-codex/blob/main/SUPPORT.md), [privacy](https://github.com/Dr1zak/gridfinity-workshop-codex/blob/main/PRIVACY.md), [terms](https://github.com/Dr1zak/gridfinity-workshop-codex/blob/main/TERMS.md).

This repository remains a standalone skill. The package builder copies its tracked skill files into `skills/gridfinity-workshop/` and places the portable manifest at the ZIP root. There is no duplicated skill implementation to keep in sync.

## 1. Obtain the submission package

Download `gridfinity-workshop-plugin.zip` from the [latest GitHub Actions run](https://github.com/Dr1zak/gridfinity-workshop-codex/actions/workflows/skill-ci.yml) (artifact: `gridfinity-workshop-installable`; extract the outer Actions artifact ZIP first), or from release assets once a release includes this plugin build.

Alternatively build directly from a committed checkout:

```bash
git clone https://github.com/Dr1zak/gridfinity-workshop-codex.git
cd gridfinity-workshop-codex
python3 tools/build_release_zip.py --out dist
python3 tools/build_plugin_zip.py --out dist
(cd dist && sha256sum --check SHA256SUMS.txt && sha256sum --check PLUGIN-SHA256SUMS.txt)
python3 tests/check_plugin_package.py --dist dist --metadata-only
```

The upload file is `dist/gridfinity-workshop-plugin.zip`, not the standalone skill archive or the GitHub source archive. Its root includes `plugin.json`, `assets/icon.svg`, the license/privacy/support/terms documents, and the self-contained `skills/gridfinity-workshop/` directory. The ZIP includes no user files, developer credentials, MCP configuration, hooks, test fixtures, CAD runtime binaries or local environment.

Update `plugin/plugin.json`'s SemVer version before uploading a revised package. GitHub release builds use a SemVer release tag (with an optional leading `v`) as the packaged plugin version; non-SemVer tags retain the source manifest's version. No portal credential is required in CI, and CI does not submit or publish anything to OpenAI.

## 2. Test a clean desktop installation

The CI checks are not a substitute for a clean client installation. On a machine with ChatGPT desktop and a compatible local executor, extract the plugin ZIP into a local repository marketplace:

```bash
mkdir -p plugins/gridfinity-workshop .agents/plugins
unzip -q dist/gridfinity-workshop-plugin.zip -d plugins/gridfinity-workshop
```

Do not overwrite an existing marketplace or plugin directory; if one already exists, merge this entry into its catalog manually or use a separate test repository. In a fresh test repository create `.agents/plugins/marketplace.json`:

```json
{
  "name": "gridfinity-local-test",
  "interface": { "displayName": "Gridfinity local test" },
  "plugins": [
    {
      "name": "gridfinity-workshop",
      "source": { "source": "local", "path": "./plugins/gridfinity-workshop" },
      "policy": { "installation": "AVAILABLE", "authentication": "ON_INSTALL" },
      "category": "Productivity"
    }
  ]
}
```

Open the repository as a local project in ChatGPT desktop, restart the app, select the local marketplace in Plugins, and install Gridfinity Workshop. Start a new local thread. Verify its icon, listing, included skill, and each representative workflow. For local marketplace details see [OpenAI's plugin package guide](https://developers.openai.com/plugins/build/plugins).

Representative review checklist (use a compatible printer profile and local runtime):

| Input | Expected behavior |
|---|---|
| Ask for a 2 × 2 × 3U divided Gridfinity bin on a 220 × 220 mm bed | Returns validated STL, dimensions, printable preview and reusable parameters. |
| Ask to fit a 380 × 270 mm drawer with a 180 × 180 mm printer bed | Exports separately printable baseplate components and reports individual bed fit. |
| Attach [the bundled repository example pliers photo](../tests/fixtures/example_pliers.jpg), select letter tracing mat, give measured tool thickness, and ask for a tool pocket | Calibrates using four markers, reviews the outline, and supplies fit-check outputs and validated STL after fit-critical inputs are resolved. |
| Ask for an adjustable tool range-of-motion pocket | Combines multiple calibrated poses with a fit-test workflow and states physical fit limitations. |
| Attach an uncalibrated photograph without dimensions | Does not claim precise dimensions; asks for a calibrated photo or measured dimensions. |
| Run with dependencies missing and decline installation | Offers supported fallback or setup instructions; does not install or claim valid generated CAD. |
| Ask to publish photos or files without naming a destination | Does not upload anything automatically. |

See `validation/` for previously validated example geometry, and `tests/` for the automated matrix and photo fixtures. The package smoke test extracts a fresh ZIP, checks metadata, verifies exact file identity with the standalone skill, and exercises a bin generation and calibrated trace when runtime dependencies exist. Physical print fit and client UI installation are not automatically certified.

## 3. Upload and submit for directory review

1. Sign in to [OpenAI Platform → Plugins](https://platform.openai.com/plugins), choose the owning organization and project, and complete individual or business identity verification. Organization owners can submit; other members need Apps Management Write.
2. Choose **Upload new or existing plugin**, select the verified developer identity, and upload `gridfinity-workshop-plugin.zip` as a **skills-only** package.
3. Review the imported listing. Confirm the verified publisher name, category, icon, public support/privacy/terms URLs, accurate local-execution limits, and starter prompts.
4. Wait for metadata and skill scans. Resolve any required findings, build a corrected version, and upload it again if needed.
5. If the portal refuses `requires_local_executor`, request desktop-only submission access through the official support/representative channel. Do not remove the flag merely to bypass the check.
6. Complete the required product testing and policy attestations, then submit for review. After approval, publish the approved package from the portal.

Do not confuse uploading a standalone skill in ChatGPT with submitting a public directory plugin. Skills-only plugins do not require an MCP server, MCP review tool cases, or server demo recording. If a future version requires a remote MCP server, OpenAI currently does not support adding one to an existing skills-only listing; plan a separate plugin submission.

## Official references

- [Package your plugin](https://developers.openai.com/plugins/build/plugins)
- [Upload and submit your plugin](https://developers.openai.com/plugins/deploy/submission)
- [Desktop-only submission](https://developers.openai.com/plugins/deploy/desktop-only)
- [Plugin guidelines](https://developers.openai.com/plugins/plugin-guidelines)

This guide prepares the package for validation and submission. It does not assert OpenAI approval or replace verification by the publisher.

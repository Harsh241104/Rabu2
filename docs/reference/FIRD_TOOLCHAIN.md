# Fird authoring setup

Project-local agent `rabu-3d-artist` uses the existing Rabu design and animation skills. Reload the project to discover new tools. Verify with `codex mcp get rabu_fird`. This machine uses Blender 5.2.2 LTS and the project's Python environment. Adjust absolute paths in .codex/config.toml and .codex/fird/studio.py after moving the checkout.

## Pinned sources

- https://github.com/bestmaa/codex-blender/tree/0fad3780201e8e0134d68c20ceb6de0002b9b2a5 ? MIT. The vendor folder retains the license, MCP script, adapter and add-on. The wrapper exposes only fird_blockout via stdio. Do not start the upstream HTTP bridge.
- https://github.com/edemaistre/blender-expert-skills/tree/2c03822b33152cebe2f8fce2dded39de4ad8265c ? keep animation, expert, lighting, rigging and shading active locally. Eight optional specialties are parked in `.agents/reference/optional-blender/`. Move only the needed folder back to `.agents/skills/` before reloading.
- https://github.com/bakiclaw/blender-skill/tree/8ffe3e33ce44a1d769b9459c45717f914c816d80 ? install the root skill as blender-5x. Keep both third-party skill sets local pending license review. Their helper scripts have not been individually certified.

## Limits

A call with `{"items":[{"type":"sphere","location":[0,0,0.8],"radius":0.9,"color":[0.13,0.84,0.52]}]}` produced an editable study.blend, transparent study.png and scene.json under a unique .tmp/fird-studio subfolder. Run only on trusted local inputs. Each study consumes disk until removed. The adapter limits commands but does not isolate Blender from the operating system.

The raw sphere is visibly faceted. Use the tool for proportions only. Rigging, facial shapes, smooth shading and animation require separate reviewed authoring scripts. Keep all authoring dependencies out of packaged Rabu.

# real-3d-models

Connect the **Real 3D Models** MCP server — free, CC0, textured GLB models a
coding agent can fetch by itself.

```
https://anvolworks.com/3d-models/mcp     (streamable HTTP, no account, no key)
```

```bash
claude mcp add --transport http real-3d-models https://anvolworks.com/3d-models/mcp
codex  mcp add real-3d-models --url https://anvolworks.com/3d-models/mcp
npx add-mcp 'https://anvolworks.com/3d-models/mcp'
```

Two tools: `get_3d_models(items)` (one call for the whole scene, up to ~12
objects) and `search_3d_models(query)` (compare candidates). Returns the
closest textured model per object with size in metres, triangle count, a
preview and a download command.

Models are CC0 1.0 (mostly Poly Haven), server code MIT. Not affiliated with
Poly Haven. Repo: https://github.com/ChrisWu132/real-3d-models

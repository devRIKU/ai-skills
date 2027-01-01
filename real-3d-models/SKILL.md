---
name: real-3d-models
description: Connect the Real 3D Models MCP server (https://anvolworks.com/3d-models/mcp — streamable HTTP, no account, no key) so an agent can fetch real textured CC0 3D models (GLB/glTF) for a scene instead of grey boxes — furniture, plants, trees, lamps, tools, food, rocks, people, animals, vehicles, buildings, props. Use when a three.js, Babylon.js, Godot or Blender scene needs real objects, when the user says "get me a real sofa / chair / tree", "3D models MCP", or "real 3D models".
---

# Real 3D Models — the MCP that fetches real props

A free remote MCP server: you name what the scene needs, it returns the
closest **textured GLB** for each object with its real size in metres, its
triangle count, a preview image, and one command that downloads every file.

- **Endpoint:** `https://anvolworks.com/3d-models/mcp` (streamable HTTP)
- **Auth:** none — no account, no API key
- **Library:** ~764 CC0 models (furniture, plants, trees, rocks, lamps, tools,
  food, containers, people, animals, vehicles, buildings, electronics),
  mostly ≤ 12,000 triangles and under 600 KB (trees up to ~1 MB)
- **Licence:** models CC0 1.0 (mostly Poly Haven), server code MIT —
  commercial use, no credit needed. Not affiliated with Poly Haven.
- **Registry name:** `io.github.ChrisWu132/real-3d-models`
- **Repo:** https://github.com/ChrisWu132/real-3d-models · site: https://anvolworks.com/3d-models/

## Connect it (once per client)

```bash
# Claude Code
claude mcp add --transport http real-3d-models https://anvolworks.com/3d-models/mcp

# Codex
codex mcp add real-3d-models --url https://anvolworks.com/3d-models/mcp

# any MCP client
npx add-mcp 'https://anvolworks.com/3d-models/mcp'
```

Then check it is listed (`claude mcp list` / `codex mcp list`) and restart the
session so the two tools appear. No key to store, nothing to authorise.

## The two tools

| Tool | Use |
|---|---|
| `get_3d_models(items, max_triangles)` | the whole shopping list in **one** call — up to ~12 objects. Returns the closest match per object, with size, triangle count, preview and a download command |
| `search_3d_models(query, limit)` | compare candidates for one object before choosing; pass the chosen name back to `get_3d_models` |

Notes from the server's own instructions:

- A match that is not exact says so; objects it does not have come back
  listed as **missing** — say that plainly instead of substituting silently.
- Models over 300,000 triangles are skipped unless `max_triangles` is raised.
- The response includes a command that downloads every GLB (and one that
  inlines them into a single HTML file, for chat/artifact sandboxes where
  external links are blocked).
- The server logs which objects were asked for and which were missing or over
  the limit. Nothing else is sent.

## How to use it well

1. **Ask the scene first.** List the objects the scene needs, with a rough
   size or purpose ("a 2 m sofa, a floor lamp, a coffee table, a rug").
2. **One `get_3d_models` call** for the list; `search_3d_models` only when a
   returned model looks wrong.
3. **Respect the budget.** A web scene wants the triangle count low — check
   what came back and pass `max_triangles` when it matters.
4. **Place at real size.** The model's size is in metres; use it for scale
   instead of eyeballing.
5. **Load it:** three.js `GLTFLoader`, Babylon `SceneLoader.ImportMesh`,
   Godot `.glb` import, Blender *File → Import → glTF 2.0*.
6. **Name the source.** CC0 needs no credit, but say where the models came
   from (Poly Haven / the CC0 catalogue) in the notes.

## If the tool is not there

- The MCP is not connected in this client — run the connect command above and
  restart the session.
- The host is unreachable (offline, corporate proxy, sandbox egress list):
  say so and fall back to the skill's own geometry (boxes, lathes, sweeps) —
  do not invent a download link.
- The user is in Claude chat / an artifact: use the inline-HTML command the
  tool returns instead of a download, because external links are blocked there.

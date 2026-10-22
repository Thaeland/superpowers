# Hermes Agent Tool Mapping

Skills speak in actions ("dispatch a subagent", "create a todo", "read a file"). On Hermes Agent these resolve to the tools below.

## Tools

| Action skills request | Hermes tool |
|---|---|
| Read a file | `read_file` |
| Create a new file | `write_file` |
| Edit a file (targeted patch) | `patch` |
| Run a shell command | `terminal` |
| Search file contents | `search_files` |
| Find files by name | `search_files(pattern=..., target="files")` |
| Fetch a URL / read a webpage | `web_extract(urls=[...])` |
| Search the web | `web_search(query=...)` |
| Dispatch a subagent | `delegate_task(tasks=[{"goal": ..., "context": ...}])` |
| Task tracking | `todo_list` tool |
| Invoke a skill | `skill_view("superpowers:<skill-name>")` |

Web and search tools exist only when the current session exposes them. If
neither is available, do not invent a tool call — use an available fallback or
report that web access is unavailable.

## Instructions file

When a skill mentions "your instructions file," on Hermes Agent this is
**`AGENTS.md`** in the project directory, or **`SOUL.md`** in the Hermes home
directory (`HERMES_HOME` if set; otherwise `~/.hermes`, or
`%LOCALAPPDATA%\hermes` on Windows).

## Invoking a skill

Hermes Agent has a `skills` toolset with `skill_view` and `skills_list` tools.
The plugin registers every superpowers skill under the `superpowers:`
namespace. To invoke one, use the qualified name:

```
skill_view("superpowers:brainstorming")
skill_view("superpowers:test-driven-development")
```

If `skill_view` cannot find a superpowers skill (it may not appear in the catalog
until the plugin fully registers it), fall back to reading the SKILL.md directly
from the skills directory printed at the top of the bootstrap:

```
read_file(path="<skills directory>/<skill-name>/SKILL.md")
```

This fallback is the same mechanism used by other harnesses without native skill loading.

## Subagent dispatch

Use `delegate_task` to spawn isolated subagents for parallel or sequential
workstreams. The model-facing schema takes a `tasks` array — one entry per
subagent, each with its own `goal` and `context`:

```
delegate_task(tasks=[{"goal": "...", "context": "..."}])
```

There is no model-facing `toolsets` or `role` argument; children inherit the
parent's toolsets. If `delegate_task` is unavailable, do the work inline rather
than inventing tool calls.

## Task tracking

Use the `todo_list` tool for task tracking within a session. For multi-agent task boards, use `hermes kanban` CLI if available. Treat older `TodoWrite` references as the task-tracking action.

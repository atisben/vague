# vague

Personal development workflow toolkit. `vague install` writes `vague/assets/claude/guidelines.md` into each Claude profile's `CLAUDE.md`, between the `vague:start` and `vague:end` markers.

## Skills Location

Skills are in each Claude profile's `skills/` directory (each skill symlinked to this package's bundled `assets/skills/` by `vague install`). Edits to the bundled assets propagate live; re-run `vague install` only to add new runtimes or relink after reinstalling the package.

## State

All persistent state lives in `~/.vague/`. Never hardcode paths — always use `$VAGUE_HOME` or the default `~/.vague`.

## Testing

```bash
uv run pytest
```

The global guidelines cover `uv`, tests first, pre-commit, and the definition of done. Their source is `vague/assets/claude/guidelines.md`.

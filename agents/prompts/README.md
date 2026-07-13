# Prompts

Node prompts live inline in `agents/nodes/core_nodes.py` and
`backend/services/generator.py` next to the code that uses them — with only
eight short prompts, one file per prompt added indirection without value.
If prompts grow, move them here as `<node>.txt` and load at import time.

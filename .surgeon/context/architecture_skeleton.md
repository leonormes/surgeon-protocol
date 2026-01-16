# Architecture Skeleton

## Project Hierarchy
- src/surgeon/
  - __init__.py
  - main.py

## Interface Map

### src/surgeon/__init__.py
- `hello() -> str`

### src/surgeon/main.py
- `ensure_dirs()`: Creates .surgeon directory structure.
- `write_default_prompts()`: Writes default agent prompts to .surgeon/prompts.
- `call_gemini(system_prompt_path, history, extra_flags=None)`: Pipes chat history to the `gemini` CLI.
- `call_gemini_simple(system_prompt_path, user_input, context_files=[], extra_flags=None)`: Helper for single-turn agent interactions.
- `get_files(extensions=[...], roots=None)`: Scans for project files.
- `cmd_init(args)`: Initializes the tool.
- `cmd_map(args)`: Generates architecture map using the Librarian agent.
- `cmd_scout(args)`: Locates relevant files using the Scout agent.
- `cmd_act(args)`: Generates code changes using the Specialist agent.
- `cmd_review(args)`: Reviews changes using the Architect agent.
- `cmd_apply(args)`: Applies the generated patch.
- `main()`: CLI entry point.

## Dependency Graph
- **Internal:**
  - `src/surgeon/main.py` is self-contained but relies on the `.surgeon/` directory structure for state (prompts, context, memory).
- **External (Stdlib):**
  - `os`, `sys`, `subprocess`, `argparse`, `glob`, `re`, `shlex`
- **External (CLI):**
  - Requires `gemini` executable in PATH.

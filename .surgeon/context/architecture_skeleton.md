# Architecture Skeleton

## 1. Project Hierarchy
```text
src/
└── surgeon/
    ├── __init__.py
    └── main.py
```

## 2. Interface Map

### `src/surgeon/__init__.py`
*   **Exports**:
    *   `hello() -> str`

### `src/surgeon/main.py`
*   **Inputs**:
    *   `os`, `sys`, `subprocess`, `argparse`, `glob`, `re`
    *   `chromadb`
*   **Constants**:
    *   `SURGEON_DIR`, `CONTEXT_DIR`, `MEMORY_DIR`, `PROMPTS_DIR`, `OUTPUTS_DIR`, `VECTOR_DB_DIR`
    *   `SKELETON_FILE`, `JOURNAL_FILE`, `BRAIN_FILE`, `PLAN_FILE`, `PATCH_FILE`
*   **Functions**:
    *   `ensure_dirs() -> { ... }`
    *   `get_vector_db() -> Collection`
    *   `chunk_file(file_path, content) -> List[str]`
    *   `write_default_prompts() -> { ... }`
    *   `call_gemini(system_prompt_path, user_input, context_files, vector_context) -> Optional[str]`
    *   `get_files(extensions, roots) -> List[str]`
    *   `cmd_init(args) -> { ... }`
    *   `cmd_map(args) -> { ... }`
    *   `cmd_index(args) -> { ... }`
    *   `cmd_plan(args) -> { ... }`
    *   `cmd_act(args) -> { ... }`
    *   `cmd_review(args) -> { ... }`
    *   `cmd_apply(args) -> { ... }`
    *   `main() -> { ... }`

## 3. Dependency Graph

*   **`src/surgeon/main.py`**
    *   `cmd_init` -> `ensure_dirs`, `write_default_prompts`
    *   `cmd_map` -> `get_files`, `call_gemini`
    *   `cmd_index` -> `get_vector_db`, `get_files`, `chunk_file`
    *   `cmd_plan` -> `get_vector_db`, `call_gemini`
    *   `cmd_act` -> `call_gemini`
    *   `cmd_review` -> `call_gemini`
    *   `cmd_apply` -> `subprocess.run`
    *   `main` -> `cmd_init`, `cmd_map`, `cmd_index`, `cmd_plan`, `cmd_act`, `cmd_review`, `cmd_apply`

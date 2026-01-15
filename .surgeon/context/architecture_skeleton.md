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
- **Exports:**
  - `hello() -> str`

### `src/surgeon/main.py`
- **Inputs:**
  - `chromadb` (External Lib)
  - `subprocess` (Std Lib)
  - `sys.argv` (via `argparse`)
- **Internal Constants:**
  - `SURGEON_DIR`, `CONTEXT_DIR`, `MEMORY_DIR`, `PROMPTS_DIR`, `OUTPUTS_DIR`, `VECTOR_DB_DIR`
  - `SKELETON_FILE`, `JOURNAL_FILE`, `BRAIN_FILE`, `PLAN_FILE`, `PATCH_FILE`
- **Functions:**
  - `ensure_dirs() -> None`
  - `get_vector_db() -> chromadb.Collection`
  - `chunk_file(file_path: str, content: str) -> List[str]`
  - `write_default_prompts() -> None`
  - `call_gemini(system_prompt_path: str, user_input: str, context_files: List[str], vector_context: str) -> Optional[str]`
  - `get_files(extensions: List[str]) -> List[str]`
  - `cmd_init(args: Namespace) -> None`
  - `cmd_map(args: Namespace) -> None`
  - `cmd_index(args: Namespace) -> None`
  - `cmd_plan(args: Namespace) -> None`
  - `cmd_act(args: Namespace) -> None`
  - `cmd_review(args: Namespace) -> None`
  - `cmd_apply(args: Namespace) -> None`
  - `main() -> None`

## 3. Dependency Graph

- **`src/surgeon/main.py`**
  - **Core Utilities:**
    - `cmd_init` -> `ensure_dirs`, `write_default_prompts`
    - `cmd_map` -> `get_files`, `call_gemini`
    - `cmd_index` -> `get_vector_db`, `get_files`, `chunk_file`, `chromadb`
    - `cmd_plan` -> `get_vector_db`, `call_gemini`, `chromadb`
    - `cmd_act` -> `call_gemini`
    - `cmd_review` -> `call_gemini`
    - `cmd_apply` -> `subprocess`
  - **External Integrations:**
    - `call_gemini` -> `subprocess` (calls `gemini` CLI executable)
    - `get_vector_db` -> `chromadb.PersistentClient`, `embedding_functions.SentenceTransformerEmbeddingFunction`

# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "chromadb",
#     "sentence-transformers",
# ]
# ///

import os
import sys
import subprocess
import argparse
import glob
import re
import chromadb
from chromadb.utils import embedding_functions

# Configuration
SURGEON_DIR = ".surgeon"
CONTEXT_DIR = os.path.join(SURGEON_DIR, "context")
MEMORY_DIR = os.path.join(SURGEON_DIR, "memory")
PROMPTS_DIR = os.path.join(SURGEON_DIR, "prompts")
OUTPUTS_DIR = os.path.join(SURGEON_DIR, "outputs")
VECTOR_DB_DIR = os.path.join(SURGEON_DIR, "vector_db")

# File Paths
SKELETON_FILE = os.path.join(CONTEXT_DIR, "architecture_skeleton.md")
JOURNAL_FILE = "project_journal.md"
BRAIN_FILE = "PROJECT_BRAIN.md"
PLAN_FILE = os.path.join(MEMORY_DIR, "current_plan.md")
PATCH_FILE = os.path.join(OUTPUTS_DIR, "patch.diff")

def ensure_dirs():
    """Creates the necessary directory structure."""
    for d in [SURGEON_DIR, CONTEXT_DIR, MEMORY_DIR, PROMPTS_DIR, OUTPUTS_DIR, VECTOR_DB_DIR]:
        os.makedirs(d, exist_ok=True)

def get_vector_db():
    """Initialises the local Vector DB with a default embedding model."""
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    client = chromadb.PersistentClient(path=VECTOR_DB_DIR)
    collection = client.get_or_create_collection(name="codebase", embedding_function=ef)
    return collection

def chunk_file(file_path, content):
    """Chunks code by double newlines."""
    chunks = content.split("\n\n")
    return [c.strip() for c in chunks if len(c.strip()) > 50]

def write_default_prompts():
    """Writes the default 'Surgical Team' prompts."""
    prompts = {
        "librarian.txt": """
Role: You are The Librarian.
Objective: Create a Macro-Level Map of the provided codebase.
Instructions:
1. Project Hierarchy: Tree view of modules.
2. Interface Map: List ONLY Inputs (Types/Variables) and Outputs (Returns/Exports) for each file.
3. Dependency Graph: Who calls whom?
Strict Constraints: IGNORE implementation details. Use { ... } placeholders. Focus on boundaries.
""",
        "orchestrator.txt": """
Role: You are the Chief Surgeon (Orchestrator).
Objective: Create a specific Plan of Attack based on the User Request, the Map, and the Journal.
Instructions:
1. Analyze the Request against the Architecture Map.
2. Create a step-by-step implementation plan.
3. CRITICAL: List the specific file paths needed for this task in a block labeled '## TARGET FILES'.
""",
        "specialist.txt": """
Role: You are the Specialist (Worker Agent).
Objective: Implement the changes described in the Plan.
Context: You have the Architecture Map (for types) and the specific Target Files (for logic).

Strict Constraints:
1. Adhere to the Types in the Map.
2. OUTPUT FORMAT: STRICTLY SEARCH/REPLACE BLOCKS.
   - For each change, provide a block in this exact format:
   
<<<< FILE: path/to/file
[Exact content to replace]
====
[New content to replace with]
>>>>

   - The "SEARCH" block (between <<<< and ====) must match the existing file content EXACTLY, line by line, character by character.
   - Include enough context (3-5 lines) in the SEARCH block to ensure uniqueness.
   - Do NOT omit lines in the SEARCH block with "..." unless strictly necessary.
   - Output multiple blocks for multiple changes.
   - DO NOT surround with markdown code blocks (```).
""",
        "architect.txt": """
Role: You are a Senior Systems Architect.
Objective: Review the proposed code changes.
Checklist:
1. Lifecycle Integrity: Is the data pipeline respected?
2. Type Safety: Are primitive types used where NewTypes/Objects exist?
3. Module Boundaries: Any illegal private access?
Output: Start with STATUS: [PASS] or STATUS: [FAIL]. List violations if FAIL.
"""
    }
    
    for name, content in prompts.items():
        path = os.path.join(PROMPTS_DIR, name)
        # We overwrite specialist.txt to ensure the new Search/Replace instructions are applied
        if name == "specialist.txt" or not os.path.exists(path):
            with open(path, "w") as f:
                f.write(content.strip())
            print(f"Updated prompt: {path}")

def call_gemini(system_prompt_path, user_input, context_files=[], vector_context=""):
    """Pipes context + prompt to gemini-cli."""
    
    try:
        with open(system_prompt_path, 'r') as f:
            system_prompt = f.read()
    except FileNotFoundError:
        print(f"Error: Prompt file {system_prompt_path} not found.")
        return None

    context_buffer = ""
    if vector_context:
        context_buffer += f"\n\n--- RELEVANT CODE SNIPPETS (FROM LIBRARIAN) ---\n{vector_context}\n"

    for file_path in context_files:
        if os.path.exists(file_path):
            context_buffer += f"\n\n--- FILE: {file_path} ---\n"
            try:
                with open(file_path, 'r') as f:
                    context_buffer += f.read()
            except Exception as e:
                print(f"Warning: Could not read {file_path}: {e}")
    
    full_payload = f"SYSTEM INSTRUCTION:\n{system_prompt}\n\nCONTEXT:\n{context_buffer}\n\nUSER REQUEST:\n{user_input}"
    
    print("Thinking...")
    try:
        # Assumes 'gemini' accepts input via stdin. Adjust args if your CLI differs.
        result = subprocess.run(
            ['gemini'], 
            input=full_payload.encode('utf-8'), 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE
        )
        
        if result.returncode != 0:
            print(f"Gemini CLI Error: {result.stderr.decode('utf-8')}")
            return None
            
        return result.stdout.decode('utf-8')
    except FileNotFoundError:
        print("Error: 'gemini' executable not found in PATH.")
        sys.exit(1)

def get_files(extensions=["*.rs", "*.ts", "*.js", "*.py", "*.tf", "*.go", "*.md"], roots=None):
    """Helper to gather project files."""
    if roots is None:
        roots = ["."]
    files = []
    for root in roots:
        for ext in extensions:
            if root == ".":
                pattern = f"**/{ext}"
            else:
                pattern = os.path.join(root, "**", ext)
            files.extend(glob.glob(pattern, recursive=True))
            
    # Filter ignored directories
    return [f for f in files if ".surgeon" not in f and "/." not in f and "node_modules" not in f and "target" not in f and "venv" not in f]

# --- COMMANDS ---

def cmd_init(args):
    ensure_dirs()
    write_default_prompts()
    if not os.path.exists(BRAIN_FILE):
        with open(BRAIN_FILE, "w") as f: f.write("# PROJECT BRAIN\n")
    if not os.path.exists(JOURNAL_FILE):
        with open(JOURNAL_FILE, "w") as f: f.write("# PROJECT JOURNAL\n")
    print("Surgeon initialized. Directories and prompts created.")

def cmd_map(args):
    print("Librarian is generating the Architecture Skeleton...")
    files = get_files(roots=args.roots)
    output = call_gemini(
        os.path.join(PROMPTS_DIR, "librarian.txt"),
        "Generate the Architecture Skeleton.",
        context_files=files
    )
    if output:
        with open(SKELETON_FILE, "w") as f:
            f.write(output)
        print(f"Map generated: {SKELETON_FILE}")

def cmd_index(args):
    """Builds/Updates the Vector Index."""
    print("Librarian is building the Semantic Index (Vector Search)...")
    collection = get_vector_db()
    files = get_files(roots=args.roots)

    count = 0
    for file_path in files:
        try:
            with open(file_path, 'r') as f:
                content = f.read()
            
            chunks = chunk_file(file_path, content)
            if not chunks: continue

            ids = [f"{file_path}:{i}" for i in range(len(chunks))]
            metadatas = [{"source": file_path} for _ in chunks]
            
            collection.upsert(
                documents=chunks,
                ids=ids,
                metadatas=metadatas
            )
            count += len(chunks)
            print(f"Indexed {file_path} ({len(chunks)} chunks)")
        except Exception as e:
            print(f"Skipped {file_path}: {e}")
    print(f"\nIndex complete. {count} chunks stored in {VECTOR_DB_DIR}")

def cmd_plan(args):
    task = args.task
    if not task:
        print("Error: Please provide a task description.")
        return

    print("Librarian is searching archives...")
    collection = get_vector_db()
    results = collection.query(query_texts=[task], n_results=5)
    
    vector_context = ""
    if results['documents']:
        for i, doc in enumerate(results['documents'][0]):
            source = results['metadatas'][0][i]['source']
            vector_context += f"--- Snippet from {source} ---\n{doc}\n\n"

    print("Orchestrator is planning...")
    output = call_gemini(
        os.path.join(PROMPTS_DIR, "orchestrator.txt"),
        task,
        context_files=[BRAIN_FILE, SKELETON_FILE, JOURNAL_FILE],
        vector_context=vector_context
    )
    
    if output:
        with open(PLAN_FILE, "w") as f:
            f.write(output)
        print(f"Plan created: {PLAN_FILE}")
        print("Review the plan. If it looks correct, run 'uv run surgeon.py act'.")

def cmd_act(args):
    if not os.path.exists(PLAN_FILE):
        print("Error: No plan found. Run 'plan' first.")
        return

    # Parse Plan for Target Files
    target_files = []
    with open(PLAN_FILE, 'r') as f:
        lines = f.readlines()
        capture = False
        for line in lines:
            if "## TARGET FILES" in line.upper():
                capture = True
                continue
            if capture:
                if line.strip().startswith("#") or line.strip() == "":
                    continue
                clean_line = line.strip().replace("- ", "").replace("* ", "").replace("`", "")
                if os.path.exists(clean_line):
                    target_files.append(clean_line)
    
    if not target_files:
        print("Warning: No target files found in Plan. Relying on Skeleton.")
    else:
        print(f"Specialist targeting: {target_files}")

    print("Specialist is coding...")
    output = call_gemini(
        os.path.join(PROMPTS_DIR, "specialist.txt"),
        "Implement the plan.",
        context_files=[SKELETON_FILE, PLAN_FILE] + target_files
    )
    
    # OUTPUT CLEANING: Extract Diff if wrapped in markdown
    if output:
        clean_output = output.strip()
        
        # 1. Try to unwrap markdown code blocks first
        # Regex handles ```diff, ```git, or just ```
        code_block_pattern = r"```(?:\w+)?\n(.*?)```"
        match = re.search(code_block_pattern, output, re.DOTALL)
        if match:
            clean_output = match.group(1)

        with open(PATCH_FILE, "w") as f:
            f.write(clean_output)
        print(f"Diff generated: {PATCH_FILE}")
        print("Run 'uv run surgeon.py review' to verify, then 'uv run surgeon.py apply'.")

def cmd_review(args):
    if not os.path.exists(PATCH_FILE):
        print("Error: No output to review. Run 'act' first.")
        return

    print("Architect is reviewing...")
    output = call_gemini(
        os.path.join(PROMPTS_DIR, "architect.txt"),
        "Review this code.",
        context_files=[SKELETON_FILE, PATCH_FILE]
    )
    
    print("\n--- ARCHITECT REPORT ---")
    print(output)
    print("------------------------")

def cmd_apply(args):
    """Applies the generated changes using Search/Replace blocks."""
    if not os.path.exists(PATCH_FILE):
        print("Error: No patch found at .surgeon/outputs/patch.diff")
        return

    print(f"Applying changes from {PATCH_FILE}...")
    
    with open(PATCH_FILE, 'r') as f:
        patch_content = f.read()

    # Parse blocks
    # Format:
    # <<<< FILE: path/to/file
    # [search content]
    # ====
    # [replace content]
    # >>>>
    
    pattern = r"<<<< FILE: (.*?)\n(.*?)====\n(.*?)>>>>"
    matches = re.findall(pattern, patch_content, re.DOTALL)
    
    if not matches:
        print("No valid Search/Replace blocks found.")
        print("Checking if it's a legacy git diff...")
        # Fallback to git apply if it looks like a diff
        if "diff --git" in patch_content:
             try:
                subprocess.run(["git", "apply", PATCH_FILE], check=True)
                print("Success! Applied as git patch.")
             except subprocess.CalledProcessError:
                print("Failed to apply as git patch.")
        return

    for file_path, search_block, replace_block in matches:
        file_path = file_path.strip()
        
        if not os.path.exists(file_path):
            print(f"Error: File not found: {file_path}")
            continue
            
        with open(file_path, 'r') as f:
            content = f.read()
            
        # Normalize line endings for matching
        search_block = search_block.rstrip() # remove trailing newline from block
        
        if search_block not in content:
            print(f"Error: Could not find search block in {file_path}")
            print(f"--- Search Block ---\n{search_block}\n--------------------")
            continue
            
        new_content = content.replace(search_block, replace_block.rstrip())
        
        with open(file_path, 'w') as f:
            f.write(new_content)
        print(f"Applied change to {file_path}")

    print("Apply complete.")

def main():
    parser = argparse.ArgumentParser(description="AI Surgical Team Orchestrator")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("init", help="Initialize the .surgeon directory")
    
    map_parser = subparsers.add_parser("map", help="Generate the Architecture Skeleton")
    map_parser.add_argument("--roots", nargs="*", default=["."], help="List of root directories to scan")
    
    index_parser = subparsers.add_parser("index", help="Build the Vector Index")
    index_parser.add_argument("--roots", nargs="*", default=["."], help="List of root directories to scan")
    
    plan_parser = subparsers.add_parser("plan", help="Create an implementation plan")
    plan_parser.add_argument("task", nargs="?", help="The task description")

    subparsers.add_parser("act", help="Execute the plan (generate code)")
    subparsers.add_parser("review", help="Review the generated code")
    subparsers.add_parser("apply", help="Apply the generated patch (git apply)")

    args = parser.parse_args()

    if args.command == "init": cmd_init(args)
    elif args.command == "map": cmd_map(args)
    elif args.command == "index": cmd_index(args)
    elif args.command == "plan": cmd_plan(args)
    elif args.command == "act": cmd_act(args)
    elif args.command == "review": cmd_review(args)
    elif args.command == "apply": cmd_apply(args)
    else: parser.print_help()

if __name__ == "__main__":
    main()

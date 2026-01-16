# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///

import os
import sys
import subprocess
import argparse
import glob
import re
import shlex

# Configuration
SURGEON_DIR = ".surgeon"
CONTEXT_DIR = os.path.join(SURGEON_DIR, "context")
MEMORY_DIR = os.path.join(SURGEON_DIR, "memory")
PROMPTS_DIR = os.path.join(SURGEON_DIR, "prompts")
OUTPUTS_DIR = os.path.join(SURGEON_DIR, "outputs")

# File Paths
SKELETON_FILE = os.path.join(CONTEXT_DIR, "architecture_skeleton.md")
JOURNAL_FILE = "project_journal.md"
BRAIN_FILE = "PROJECT_BRAIN.md"
PLAN_FILE = os.path.join(MEMORY_DIR, "current_plan.md")
PATCH_FILE = os.path.join(OUTPUTS_DIR, "patch.diff")

def ensure_dirs():
    """Creates the necessary directory structure."""
    for d in [SURGEON_DIR, CONTEXT_DIR, MEMORY_DIR, PROMPTS_DIR, OUTPUTS_DIR]:
        os.makedirs(d, exist_ok=True)

def write_default_prompts():
    """Writes the default 'Surgical Team' prompts."""
    prompts = {
        "librarian.txt": """
Role: You are The Librarian.
Objective: Create a Macro-Level Map of the provided codebase using Tree-sitter MCP tools.
Instructions:
1. Initialize: Use `register_project_tool` to set up the project context.
2. Type Registry: Use `get_symbols` on key files (e.g., models, types, interfaces) to extract structs/traits/classes.
3. Module Graph: Use `get_dependencies` to build the dependency graph.
4. Output: Generate the "Architecture Skeleton" markdown.
   - Project Hierarchy
   - Interface Map (Verified signatures only)
   - Dependency Graph

Strict Constraints:
- Do NOT output raw code.
- Output verified signatures found by the AST.
""",
        "scout.txt": """
Role: You are The Scout (Active Retrieval Agent).
Objective: Locate the specific files required to complete the User's Request.

Capabilities:
- Tree-sitter Tools: `find_usage` (Call Hierarchy), `get_ast` (Structure/Data Transformation).
- Bash Tools: `ls`, `fd`, `rg`.
- File Tools: `read_file` (or `cat`).

Workflow:
1. Analyze the Request.
2. Use `find_usage` to trace "Who calls this?".
3. Use `get_ast` to inspect "How is this built?".
4. Fallback to `rg` for text literals or comments.
5. Combine tools as needed to locate the EXACT target files.

Final Output:
When you have found the files, output: `FOUND: [list of file paths]`.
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
        # Force update librarian and scout to ensure new protocol is used, otherwise only create if missing
        if name in ["librarian.txt", "scout.txt"] or not os.path.exists(path):
            with open(path, "w") as f:
                f.write(content.strip())
            print(f"Updated prompt: {path}")

def call_gemini(system_prompt_path, history, extra_flags=None):
    """Pipes full chat history to gemini-cli."""
    try:
        with open(system_prompt_path, 'r') as f:
            system_prompt = f.read()
    except FileNotFoundError:
        print(f"Error: Prompt file {system_prompt_path} not found.")
        return None

    # Construct the conversation for the CLI
    full_payload = f"SYSTEM: {system_prompt}\n\n"
    for msg in history:
        role = msg['role'].upper()
        content = msg['content']
        full_payload += f"{role}: {content}\n\n"
    
    full_payload += "MODEL:"

    cmd = ['gemini']
    if extra_flags:
        cmd.extend(extra_flags)

    try:
        result = subprocess.run(
            cmd, 
            input=full_payload.encode('utf-8'), 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE
        )
        
        if result.returncode != 0:
            print(f"Gemini CLI Error: {result.stderr.decode('utf-8')}")
            return None
            
        return result.stdout.decode('utf-8').strip()
    except FileNotFoundError:
        print("Error: 'gemini' executable not found in PATH.")
        sys.exit(1)
    except Exception as e:
        print(f"Gemini Error: {e}")
        sys.exit(1)

def call_gemini_simple(system_prompt_path, user_input, context_files=[], extra_flags=None):
    """Helper for single-turn commands (map, act, review)."""
    history = []
    
    context_buffer = ""
    for file_path in context_files:
        if os.path.exists(file_path):
            context_buffer += f"\n\n--- FILE: {file_path} ---\n"
            try:
                with open(file_path, 'r') as f:
                    context_buffer += f.read()
            except Exception as e:
                print(f"Warning: Could not read {file_path}: {e}")
    
    if context_buffer:
        history.append({"role": "user", "content": f"CONTEXT:\n{context_buffer}\n\nTASK:\n{user_input}"})
    else:
        history.append({"role": "user", "content": user_input})

    return call_gemini(system_prompt_path, history, extra_flags=extra_flags)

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
    print("Librarian is generating the Architecture Skeleton using Tree-sitter (Autonomous)...")
    
    # 1. Resolve Absolute Paths for all roots
    roots = [os.path.abspath(r) for r in args.roots]
    roots_formatted = "\n".join([f"- {r}" for r in roots])
    
    # 2. Dynamic Prompt Construction
    prompt_override = f"""
TASK: Generate a Federated Architecture Map for a multi-root workspace.

TARGET ROOTS:
{roots_formatted}

INSTRUCTIONS:
1. Initialize: Call `register_project_tool` for EACH of the target roots listed above.
2. Discovery:
   - For each root, use `get_symbols` and `get_dependencies`.
   - Fallback: Use `list_files` if Tree-sitter fails.
3. Synthesis:
   - Generate the "Architecture Skeleton" markdown.
4. Output:
   - YOU MUST use the `write_file` tool to save the report to: {os.path.abspath(SKELETON_FILE)}
   - Do not just output the text; write it to disk.

"""

    # 3. Force Tool Usage with Auto-Approval
    # We pass --approval-mode yolo (or --yolo) to allow the agent to run tools autonomously.
    output = call_gemini_simple(
        os.path.join(PROMPTS_DIR, "librarian.txt"),
        prompt_override,
        context_files=[],
        extra_flags=["--approval-mode", "yolo"]
    )
    
    # Backup: If the agent output text but didn't write the file (or failed to), we try to capture it.
    if output and not os.path.exists(SKELETON_FILE):
        print("Agent returned text (writing to file as backup)...")
        with open(SKELETON_FILE, "w") as f:
            f.write(output)
            
    print(f"Map generation complete: {SKELETON_FILE}")

def cmd_scout(args):
    """The Map-Guided Scout: Uses Tree-sitter & Search tools."""
    task = args.task
    if not task:
        print("Error: Please provide a task description.")
        return

    print(f"🕵️  Scout is investigating: '{task}'")

    context_header = ""
    
    if os.path.exists(BRAIN_FILE):
        with open(BRAIN_FILE, "r") as f:
            context_header += f"\n\n=== PROJECT BRAIN (RULES) ===\n{f.read()}\n"
    
    if os.path.exists(SKELETON_FILE):
        with open(SKELETON_FILE, "r") as f:
            context_header += f"\n\n=== ARCHITECTURE MAP (THE FOREST) ===\n{f.read()}\n"
    else:
        print("⚠️  Warning: No Architecture Map found. Run 'surgeon map' first for smarter searching.")

    # Scout now relies on the CLI's MCP loop to execute the investigation
    user_prompt = f"""
CONTEXT:
{context_header}

TASK:
{task}

INSTRUCTIONS:
1. Analyze the ARCHITECTURE MAP to locate relevant modules.
2. Use Tree-sitter tools (`find_usage`, `get_ast`) and Bash tools (`ls`, `fd`, `rg`) to verify implementation details.
3. When you have found the files that need changing, output `FOUND: [list of file paths]`.
"""

    # Enable autonomous loop for Scout too
    output = call_gemini_simple(
        os.path.join(PROMPTS_DIR, "scout.txt"), 
        user_prompt,
        extra_flags=["--approval-mode", "yolo"]
    )
    
    if not output:
        print("Error: No response from Gemini.")
        return
        
    print(f"\n🤖 Agent Report:\n{output}")
    
    # Parse output for FOUND list
    found_match = re.search(r"FOUND:\s*(\[.*?\])", output, re.DOTALL)
    
    if found_match:
        try:
            files_str = found_match.group(1).strip("[]")
            relevant_files = [f.strip().strip("'" ).strip('"') for f in files_str.split(",") if f.strip()]
            
            if relevant_files:
                with open(PLAN_FILE, "w") as f:
                    f.write(f"# Plan for: {task}\n\n")
                    f.write("## TARGET FILES\n")
                    for rf in relevant_files:
                        f.write(f"- {rf}\n")
                print(f"\n✅ Scout identified targets: {relevant_files}")
                print(f"🎯 Plan saved to {PLAN_FILE}. Run 'surgeon act' next.")

                # --- AUDIT LOGGING ---
                try:
                    current_date = subprocess.check_output(['date']).decode('utf-8').strip()
                    with open(JOURNAL_FILE, "a") as f:
                        f.write(f"\n\n## Scout Report: {task}\n")
                        f.write(f"Date: {current_date}\n\n")
                        f.write("### Reasoning\n")
                        # output contains the agent's full response/reasoning
                        f.write(f"{output}\n\n") 
                        f.write("### Identified Targets\n")
                        for rf in relevant_files:
                            f.write(f"- {rf}\n")
                    print(f"📝 Audit Report saved to {JOURNAL_FILE}")
                except Exception as e:
                    print(f"Warning: Failed to write to journal: {e}")
            else:
                 print("❌ Scout found empty file list.")
        except Exception as e:
            print(f"Error parsing file list: {e}")
    else:
        print("❌ Scout did not output 'FOUND: [...]'.")

def cmd_act(args):
    if not os.path.exists(PLAN_FILE):
        print("Error: No plan found. Run 'scout' first.")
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
                else:
                    print(f"Warning: Target file not found (skipping): {clean_line}")
    
    if not target_files:
        print("Warning: No target files found in Plan. Relying on Skeleton.")
    else:
        print(f"Specialist targeting: {target_files}")

    print("Specialist is coding...")
    output = call_gemini_simple(
        os.path.join(PROMPTS_DIR, "specialist.txt"),
        "Implement the plan.",
        context_files=[SKELETON_FILE, PLAN_FILE] + target_files
    )
    
    # OUTPUT CLEANING
    if output:
        clean_output = output.strip()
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
    output = call_gemini_simple(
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

    pattern = r"<<<< FILE: (.*?)\n(.*?)====\n(.*?)\\n>>>>"
    matches = re.findall(pattern, patch_content, re.DOTALL)
    
    if not matches:
        print("No valid Search/Replace blocks found.")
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
            
        search_block = search_block.rstrip()
        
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
    
    scout_parser = subparsers.add_parser("scout", help="Find files using Active Retrieval")
    scout_parser.add_argument("task", nargs="?", help="Task description")

    subparsers.add_parser("act", help="Execute the plan (generate code)")
    subparsers.add_parser("review", help="Review the generated code")
    subparsers.add_parser("apply", help="Apply the generated patch")

    args = parser.parse_args()

    if args.command == "init": cmd_init(args)
    elif args.command == "map": cmd_map(args)
    elif args.command == "scout": cmd_scout(args)
    elif args.command == "act": cmd_act(args)
    elif args.command == "review": cmd_review(args)
    elif args.command == "apply": cmd_apply(args)
    else: parser.print_help()

if __name__ == "__main__":
    main()
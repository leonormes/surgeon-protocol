# Surgeon Protocol Federated Architecture Map

## Overview

The Surgeon Protocol is a tool designed to automate and streamline various tasks within software projects. This document outlines its federated architecture, detailing how different modules interact with one another.

## File Structure

### Root: /Volumes/DAL/Fitfile/gitlab/FITFILE/Tools/surgeon-protocol

- **Configuration Files**
  - `.geminiignore`
  - `.gitignore`
  - `.python-version`
  - `.surgeonignore`
  - `pyproject.toml`

- **Documentation and Planning**
  - `PROJECT_BRAIN.md`
  - `README.md`
  - `project_journal.md`
  - `.surgeon/context/architecture_skeleton.md`
  - `.surgeon/memory/current_plan.md`

- **Prompts**
  - `.surgeon/prompts/architect.txt`
  - `.surgeon/prompts/librarian.txt`
  - `.surgeon/prompts/orchestrator.txt`
  - `.surgeon/prompts/scout.txt`
  - `.surgeon/prompts/specialist.txt`

- **Source Code**
  - `src/surgeon/__init__.py`
  - `src/surgeon/main.py`
  - `src/surgeon/py.typed`
- **Lock File**
  - `uv.lock`

## Modules and Their Interfaces

### Module: src/surgeon/main.py

**Functions:**

1. **ensure_dirs()**
   - **Inputs:** None
   - **Outputs:** Creates necessary directories.
   - **Description:** Ensures all required directories exist for the tool to function.

2. **write_default_prompts()**
   - **Inputs:** None
   - **Outputs:** Writes default prompts to specified files.
   - **Description:** Initializes prompt files with predefined templates.

3. **call_gemini(system_prompt_path, history)**
   - **Inputs:**
     - `system_prompt_path`: Path to the system prompt file.
     - `history`: History of previous interactions.
   - **Outputs:** Response from Gemini model.
   - **Description:** Calls the Gemini API with the provided system prompt and interaction history.

4. **call_ollama(model, prompt)**
   - **Inputs:**
     - `model`: The Ollama model to use.
     - `prompt`: User input or instruction for the model.
   - **Outputs:** Response from the specified Ollama model.
   - **Description:** Calls the specified Ollama model with the given prompt.

5. **call_gemini_simple(system_prompt_path, user_input, context_files=[])**
   - **Inputs:**
     - `system_prompt_path`: Path to the system prompt file.
     - `user_input`: User input or instruction for the model.
     - `context_files`: Optional list of context files.
   - **Outputs:** Response from Gemini model.
   - **Description:** Simplified call to Gemini with a user input and optional context files.

6. **run_tool(cmd_list)**
   - **Inputs:**
     - `cmd_list`: List of commands to be executed by the tool.
   - **Outputs:** Result of executing the command list.
   - **Description:** Runs a series of specified tools or commands within the protocol.

7. **get_files(extensions=["*.rs", "*.ts", "*.js", "*.py", "*.tf", "*.go", "*.md"], roots=None)**
   - **Inputs:**
     - `extensions`: List of file extensions to search for.
     - `roots`: Optional list of root directories to search within.
   - **Outputs:** List of files matching the specified extensions and roots.
   - **Description:** Retrieves files from specified directories based on provided criteria.

8. **cmd_init(args)**
   - **Inputs:**
     - `args`: Command-line arguments for initialization.
   - **Outputs:** Initializes the tool with given arguments.
   - **Description:** Prepares the environment and resources needed for the tool to operate.

9. **cmd_map(args)**
   - **Inputs:**
     - `args`: Command-line arguments for mapping tasks.
   - **Outputs:** Generates a map or overview of tasks based on input arguments.
   - **Description:** Creates a visual or textual representation of project tasks.

10. **cmd_scout(args)**
    - **Inputs:**
      - `args`: Command-line arguments for scouting operations.
    - **Outputs:** Scouting results based on input criteria.
    - **Description:** Performs an exploratory action within the project, often gathering information or identifying issues.

11. **cmd_act(args)**
    - **Inputs:**
      - `args`: Command-line arguments for active tasks.
    - **Outputs:** Executes specified actions based on input parameters.
    - **Description:** Carries out direct modifications or interventions as per defined commands.

12. **cmd_review(args)**
    - **Inputs:**
      - `args`: Command-line arguments for review operations.
    - **Outputs:** Review results and feedback on project status.
    - **Description:** Conducts a thorough examination of the current state of the project, providing insights or recommendations.

13. **cmd_apply(args)**
    - **Inputs:**
      - `args`: Command-line arguments for applying changes.
    - **Outputs:** Applies specified modifications to the project.
    - **Description:** Makes permanent changes based on previous reviews or other directives.

14. **main()**
    - **Inputs:** None
    - **Outputs:** Executes the main workflow of the Surgeon Protocol.
    - **Description:** Orchestrates the overall functionality by calling other modules and managing their interactions.

### Module: src/surgeon/**init**.py

**Functions:**

1. **hello() -> str**
   - **Inputs:** None
   - **Outputs:** String "Hello".
   - **Description:** A basic initialization function, typically used for module verification or introductory purposes.

This document provides a foundational understanding of the Surgeon Protocol's architecture, focusing on the key modules and their interfaces. Each function's purpose, inputs, and outputs are clearly defined to ensure proper usage and development.


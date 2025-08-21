# HTML to MD 

This project provides a set of Python scripts to process an HTML conversation and generate a working React project, including code fragments, shell scripts, and markdown documentation.

## Main Script: `simple_process.py`

### Purpose
Chains together all processing steps to extract actions and outputs from an HTML conversation, generate shell scripts, convert outputs to markdown, and create a master markdown file with references.

### Usage

```bash
python simple_process.py <input.html> [output_dir] [project_dir]
```

- `<input.html>`: The HTML conversation file to process (e.g., `react-navbar.html`).
- `[output_dir]` (optional): Directory to store generated files. Defaults to the input file's directory.
- `[project_dir]` (optional): Directory containing the processing scripts. Defaults to the script's directory.

### Example
```bash
python simple_process.py react-navbar.html
```

### What It Does
1. **Extracts action and output fragments** from the conversation HTML.
2. **Converts action fragments to shell scripts** (in `scripts/`).
3. **Converts output fragments to markdown** (in the output directory).
4. **Creates a master markdown file** with references to all generated files.

### Output Structure
- `fragments/`: Individual action and output HTML fragments.
- `scripts/`: Shell scripts generated from action fragments.
- `output_*.md`: Markdown files generated from output fragments.
- `<input>_conversation.md`: Master markdown file with references.

### Requirements
- Python 3.x
- `beautifulsoup4` (install with `pip install beautifulsoup4`)

### Notes
- Review generated shell scripts before running, especially file paths.
- The scripts are designed for use in a React project structure.

---
For more details, see comments in each script or ask for help!

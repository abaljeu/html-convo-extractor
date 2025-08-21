#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HTML Output to Markdown Converter

This program converts HTML output files to markdown format with proper
text code blocks, preserving the original terminal/batch output formatting.

Usage: python output_to_markdown.py input.html output.md
       python output_to_markdown.py output_2.html output_2.md
"""

import re
import os
import sys
import html
from bs4 import BeautifulSoup
from pathlib import Path

if os.name == 'nt':  # Windows
    import io
    if not isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if not isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def extract_output_from_html(html_content):
    """Extract clean output content from HTML output file."""
    
    soup = BeautifulSoup(html_content, 'html.parser')
    
    code_block = soup.find('ghd-code-block')
    if not code_block:
        return False, "No ghd-code-block found"
    
    code_element = code_block.find('code')
    if not code_element:
        return False, "No code element found within ghd-code-block"
    
    raw_text = code_element.get_text()
    
    cleaned_text = clean_output_text(raw_text)
    
    return True, cleaned_text

def clean_output_text(raw_text):
    """Clean up extracted output text for markdown formatting."""
    
    lines = raw_text.split('\n')
    cleaned_lines = []
    
    for line in lines:
        line = line.rstrip()
        line = html.unescape(line)
        line = fix_output_artifacts(line)
        cleaned_lines.append(line)
    
    cleaned_output = final_output_cleanup('\n'.join(cleaned_lines))
    return cleaned_output

def fix_output_artifacts(line):
    """Fix common output artifacts in the extracted text."""
    
    replacements = {
        '&gt;': '>',
        '&lt;': '<',
        '&amp;': '&',
        '&quot;': '"',
        '&#39;': "'",
    }
    
    for old, new in replacements.items():
        line = line.replace(old, new)
    
    line_fixes = {
        r'\s*>\s*': ' > ',        # Fix shell redirections
        r'\s*<\s*': ' < ',        # Fix shell redirections
        r'\s*>>\s*': ' >> ',      # Fix shell append redirections
        r'\s*&&\s*': ' && ',      # Fix shell logical AND
        r'\s*\|\|\s*': ' || ',    # Fix shell logical OR
        r'\s+$': '',              # Remove trailing spaces
        r'\s+': ' ',              # Normalize multiple spaces to single space
    }
    
    for pattern, replacement in line_fixes.items():
        line = re.sub(pattern, replacement, line)
    
    return line.strip()

def final_output_cleanup(output):
    """Perform final cleanup on the entire output."""
    
    # Output-level cleanup
    output_fixes = {
        r'\n\s*\n\s*\n+': '\n\n',  # Remove excessive blank lines (more than 2 consecutive)
        r'^\s*\n': '',  # Remove leading blank lines
    }
    
    for pattern, replacement in output_fixes.items():
        output = re.sub(pattern, replacement, output)
    
    # Ensure output ends with single newline
    output = output.rstrip() + '\n'
    
    return output

def create_markdown_output(output_content, original_filename):
    """Create markdown with proper code block formatting."""
    
    # Extract output number from filename (e.g., "output_2.html" -> "2")
    output_match = re.search(r'output_(\d+)', original_filename)
    output_number = output_match.group(1) if output_match else "unknown"
    
    header = f"""# Command Output {output_number}
```text
"""
    
    footer = "```\n"
    
    return header + output_content + footer

def convert_output_to_markdown(input_file, output_file, verbose=True):
    """
    Convert HTML output file to markdown without user confirmation.
    
    Args:
        input_file (str): Path to input HTML file
        output_file (str): Path to output markdown file
        verbose (bool): Whether to print progress messages
    
    Returns:
        tuple: (success: bool, message: str)
    """
    
    if not os.path.exists(input_file):
        return False, f"Input file '{input_file}' does not exist"
    
    try:
        # Read and extract the output
        with open(input_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        success, result = extract_output_from_html(content)
        if not success:
            return False, result
        
        output_content = result
        
        # Create markdown with proper formatting
        final_markdown = create_markdown_output(output_content, Path(input_file).name)
        
        # Write the output file
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(final_markdown)
        
        if verbose:
            # Show final stats
            lines = output_content.split('\n')
            non_empty_lines = [line for line in lines if line.strip()]
            print(f"✓ Markdown created successfully!")
            print(f"✓ Output written to: {output_file}")
            print(f"✓ Content: {len(lines)} lines ({len(non_empty_lines)} non-empty)")
        
        return True, f"Successfully converted to {output_file}"
        
    except Exception as e:
        return False, f"Error during conversion: {str(e)}"

def analyze_output_file(html_file):
    """Analyze the output file and show what will be converted."""
    
    print(f"Analyzing: {html_file}")
    print("=" * 50)
    
    try:
        with open(html_file, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        return False, f"Error reading file: {e}"
    
    # Extract output
    success, result = extract_output_from_html(content)
    
    if not success:
        print(f"❌ {result}")
        return False, result
    
    output_content = result
    
    # Count lines
    lines = output_content.split('\n')
    non_empty_lines = [line for line in lines if line.strip()]
    
    print(f"✓ Found output content")
    print(f"✓ Total lines: {len(lines)}")
    print(f"✓ Non-empty lines: {len(non_empty_lines)}")
    
    # Show preview
    print("\nPreview (first 10 lines):")
    print("-" * 30)
    preview_lines = lines[:10]
    for i, line in enumerate(preview_lines, 1):
        print(f"{i:2d}: {line}")
    
    if len(lines) > 10:
        print(f"    ... ({len(lines) - 10} more lines)")
    
    return True, output_content

def main():
    if len(sys.argv) != 3:
        print("Usage: python output_to_markdown.py input.html output.md")
        print("Example: python output_to_markdown.py output_2.html output_2.md")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' does not exist")
        sys.exit(1)
    
    # Analyze the file first
    success, result = analyze_output_file(input_file)
    
    if not success:
        print(f"Error: {result}")
        sys.exit(1)
    
    # Ask for confirmation
    print(f"\nConvert to: {output_file}")
    response = input("Continue? (y/N): ").strip().lower()
    
    if response != 'y':
        print("Aborted.")
        sys.exit(0)
    
    # Use the conversion function
    success, message = convert_output_to_markdown(input_file, output_file, verbose=True)
    
    if not success:
        print(f"Error: {message}")
        sys.exit(1)

if __name__ == "__main__":
    main()

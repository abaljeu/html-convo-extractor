#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HTML to Shell Script Extractor

This program extracts clean shell script content from HTML action files
by stripping all HTML markup and syntax highlighting structure.

Usage: python extract_script.py input.html output.sh
       python extract_script.py action_2.html action_2.sh
"""

import re
import os
import sys
import html
from bs4 import BeautifulSoup
from pathlib import Path

# Ensure UTF-8 encoding for Windows
if os.name == 'nt':  # Windows
    import io
    if not isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if not isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def extract_code_from_html(html_content):
    """Extract clean code content from HTML action file."""
    
    # First extract the <ghd-code-block>...</ghd-code-block> region
    ghd_match = re.search(r'<ghd-code-block[\s\S]*?>([\s\S]*?)</ghd-code-block>', html_content, re.IGNORECASE)
    if not ghd_match:
        return False, "No <ghd-code-block> found in HTML"

    ghd_content = ghd_match.group(1)

    # Now extract the <code>...</code> block from within the ghd-code-block
    code_match = re.search(r'<code[^>]*>([\s\S]*?)</code>', ghd_content, re.IGNORECASE)
    if not code_match:
        return False, "No <code> block found within <ghd-code-block>"

    code_html = code_match.group(1)

    # Remove all HTML tags but preserve whitespace
    code_no_tags = re.sub(r'<[^>]+>', '', code_html)

    # Unescape HTML entities
    code_unescaped = html.unescape(code_no_tags)

    # Normalize line endings
    code_lines = code_unescaped.splitlines()
    # Remove possible leading/trailing blank lines, but preserve indentation
    while code_lines and code_lines[0].strip() == '':
        code_lines.pop(0)
    while code_lines and code_lines[-1].strip() == '':
        code_lines.pop()
    raw_text = '\n'.join(code_lines)

    cleaned_text = clean_shell_script(raw_text)
    return True, cleaned_text

def clean_shell_script(raw_text):
    """Clean up extracted shell script text."""
    
    lines = raw_text.split('\n')
    cleaned_lines = []
    
    for line in lines:
        # Do not strip whitespace
#        line = line.rstrip()

 #       if not line.strip():
  #          if cleaned_lines and cleaned_lines[-1] != '':
   #             cleaned_lines.append('')
    #        continue

        line = html.unescape(line)
        line = fix_syntax_highlighting_artifacts(line)
        cleaned_lines.append(line)
    
    cleaned_script = '\n'.join(cleaned_lines)
    cleaned_script = final_cleanup(cleaned_script)
    
    return cleaned_script

def fix_syntax_highlighting_artifacts(line):
    """Fix common syntax highlighting artifacts in the extracted text."""
    
    # Fix HTML-encoded characters that might remain
    replacements = {
        '&gt;': '>',
        '&lt;': '<',
        '&amp;': '&',
        '&quot;': '"',
        '&#39;': "'",
    }
    
    for old, new in replacements.items():
        line = line.replace(old, new)
    
    # Fix broken operators that got split by syntax highlighting
    operator_fixes = {
        r'=\s+>': '=>',           # Fix arrow functions: = > to =>
        r'<\s+<': '<<',           # Fix heredoc: < < to <<
        r'>\s+>': '>>',           # Fix append redirect: > > to >>
        r'&\s+&': '&&',           # Fix logical AND: & & to &&
        r'\|\s+\|': '||',         # Fix logical OR: | | to ||
        r'<\s+/': '</',           # Fix closing tags: < / to </
    }
    
    for pattern, replacement in operator_fixes.items():
        line = re.sub(pattern, replacement, line)
    
    # Clean up general spacing around shell operators (but preserve heredoc spacing)
    if '<<' not in line:  # Don't mess with heredoc lines
        line_fixes = {
            r'\s+>\s+': ' > ',
            r'\s+<\s+': ' < ',
            r'\s+\|\s+': ' | ',
        }
        for pattern, replacement in line_fixes.items():
            line = re.sub(pattern, replacement, line)
    
    # Clean up excessive whitespace
    # line = re.sub(r'\s+$', '', line)  # Remove trailing spaces
    # line = re.sub(r'^\s+', '', line)  # Remove leading spaces (but preserve indentation in clean_shell_script)
    
    return line

def final_cleanup(script):
    """Perform final cleanup on the entire script."""
    
    # Script-level regex fixes
    script_fixes = {
        r'\n\s*\n\s*\n+': '\n\n',  
        r'\n(if\s)': r'\n\n\1',    
        r'\n(for\s)': r'\n\n\1',
        r'\n(while\s)': r'\n\n\1',
        r'\n(function\s)': r'\n\n\1',
        r'\n(#\s[A-Z])': r'\n\n\1',  
        r'\n(fi|done|esac)\n': r'\n\1\n\n',  
    }
    
    for pattern, replacement in script_fixes.items():
        script = re.sub(pattern, replacement, script)
    
    lines = script.split('\n')
    lines = [line.rstrip() for line in lines]
    script = '\n'.join(lines)
    
    script = script.rstrip() + '\n'
    
    # Replace /workspace/ with ../ for local relative paths
    script = script.replace('/workspace/', '../')
    return script

def add_shebang_and_header(script, original_filename):
    """Add shebang and header comment to the script."""
    
    header = f"""#!/bin/bash
# Extracted from: {original_filename}
# Generated by extract_script.py

"""
    return header + script

def extract_sh_from_html(input_file, output_file, verbose=True):
   
    if not os.path.exists(input_file):
        return False, f"Input file '{input_file}' does not exist"
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        success, result = extract_code_from_html(content)
        if not success:
            return False, result
        
        final_script = add_shebang_and_header(result, Path(input_file).name)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(final_script)
        
        return True, f"Successfully extracted to {output_file}"
        
    except Exception as e:
        return False, f"Error during extraction: {str(e)}"

def main():
    if len(sys.argv) != 3:
        print("Usage: python extract_script.py input.html output.sh")
        print("Example: python extract_script.py action_2.html action_2.sh")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' does not exist")
        sys.exit(1)
    
    success, message = extract_sh_from_html(input_file, output_file, verbose=True)
    
    if not success:
        print(f"Error: {message}")
        sys.exit(1)

if __name__ == "__main__":
    main()

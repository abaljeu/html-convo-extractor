#!/usr/bin/env python3
"""
HTML Action Block Extractor

This program extracts collapsed Action and Action output blocks from an HTML file
and creates separate HTML fragments for each block, replacing the original content
with references to these fragments.

Usage: python extract_actions.py input.html output.html
"""

import re
import os
import sys
from bs4 import BeautifulSoup, NavigableString
from pathlib import Path

def find_assistant_section(soup):
    """Find the start of the Assistant section in the HTML."""
    # Look for the Assistant tag
    assistant_tags = soup.find_all(string=re.compile(r'✨ Assistant'))
    if not assistant_tags:
        print("Warning: Could not find Assistant section marker")
        return None
    
    # Find the parent div that contains the assistant content
    assistant_tag = assistant_tags[0]
    current = assistant_tag
    while current:
        if hasattr(current, 'name') and current.name == 'div':
            # Look for the statement div
            if 'statement' in str(current.get('class', [])):
                return current
        current = current.parent
    
    return None

def extract_action_blocks_raw(html_content):
    """Extract all Action and Action output blocks from the HTML using raw slicing."""
    # Regex to match <details class="tool-chunk">...</details> blocks (non-greedy)
    pattern = re.compile(r"<details[^>]*class=[\"\\']tool-chunk[\"\\'][^>]*>.*?</details>", re.DOTALL)
    matches = list(pattern.finditer(html_content))
    extracted_blocks = []
    for i, match in enumerate(matches):
        raw_block = match.group(0)
        # Use BeautifulSoup to classify the block
        soup = BeautifulSoup(raw_block, 'html.parser')
        summary = soup.find('summary')
        if not summary:
            continue
        icon_element = summary.find('mat-icon')
        if not icon_element:
            continue
        icon_text = icon_element.get_text(strip=False)
        header_div = summary.find('div', class_='header')
        if not header_div:
            continue
        header_text = header_div.get_text(strip=False)
        if 'handyman' in icon_text and 'Action' in header_text and 'output' not in header_text.lower():
            block_type = 'action'
            block_num = (i // 2) + 1
        elif 'analytics' in icon_text and 'Action output' in header_text:
            block_type = 'output'
            block_num = (i // 2) + 1
        else:
            continue
        fragment_info = {
            'type': block_type,
            'number': block_num,
            'filename': f'{block_type}_{block_num}.html',
            'content': raw_block,
            'start': match.start(),
            'end': match.end()
        }
        extracted_blocks.append(fragment_info)
    return extracted_blocks


def create_fragment_files(extracted_blocks, output_dir):
    """Create separate HTML fragment files for each extracted block."""
    
    os.makedirs(output_dir, exist_ok=True)
    
    for block in extracted_blocks:
        fragment_path = os.path.join(output_dir, block['filename'])

        # IMPORTANT: Do not alter or normalize whitespace in code block content.
        # The following preserves all internal spacing/indentation as in the source HTML.
        fragment_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset=\"UTF-8\">
    <title>{block['type'].title()} {block['number']}</title>
</head>
<body>
{block['content']}
</body>
</html>
"""

        # Write the fragment as-is, preserving all whitespace and indentation
        with open(fragment_path, 'w', encoding='utf-8') as f:
            f.write(fragment_html)

        print(f"Created fragment: {block['filename']}")

def replace_blocks_with_references(soup, extracted_blocks, output_dir):
    """Replace the original blocks with references to the fragment files."""
    
    for block in extracted_blocks:
        original_element = block['original_element']
        
        # Create a reference element
        reference_html = f"""
<div class="action-reference" data-type="{block['type']}" data-number="{block['number']}">
    <p><strong>📁 {block['type'].title()} {block['number']}</strong></p>
    <p>Content extracted to: <a href="{block['filename']}">{block['filename']}</a></p>
    <details>
        <summary>View inline (click to expand)</summary>
        <iframe src="{block['filename']}" width="100%" height="400" frameborder="1"></iframe>
    </details>
</div>
"""
        
        # Parse the reference HTML and replace the original element
        reference_soup = BeautifulSoup(reference_html, 'html.parser')
        reference_element = reference_soup.find('div', class_='action-reference')
        
        # Replace the original element with the reference
        original_element.replace_with(reference_element)

def analyze_html_structure(html_file):
    """Analyze and print the structure of action blocks in the HTML file."""
    with open(html_file, 'r', encoding='utf-8') as f:
        content = f.read()

    print(f"Analyzing HTML file: {html_file}")
    print("=" * 50)

    # Extract action blocks using raw slicing
    action_blocks = extract_action_blocks_raw(content)

    print(f"\nFound {len(action_blocks)} action blocks:")
    print("-" * 30)

    for i, block in enumerate(action_blocks):
        print(f"{i+1}. {block['type'].title()} {block['number']} -> {block['filename']}")

    return content, action_blocks

def main():
    if len(sys.argv) != 3:
        print("Usage: python extract_actions.py input.html output.html")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' does not exist")
        sys.exit(1)
    
    # Create output directory for fragments
    output_dir = Path(output_file).parent
    fragments_dir = output_dir / "fragments"
    
    # Analyze the HTML structure first
    content, extracted_blocks = analyze_html_structure(input_file)

    if not extracted_blocks:
        print("No action blocks found. Exiting.")
        sys.exit(1)

    # Ask user for confirmation
    print(f"\nThis will create {len(extracted_blocks)} fragment files in '{fragments_dir}'")
    response = input("Continue? (y/N): ").strip().lower()

    if response != 'y':
        print("Aborted.")
        sys.exit(0)

    # Create fragment files
    print("\nCreating fragment files...")
    create_fragment_files(extracted_blocks, fragments_dir)

    # Replace blocks with references in the raw HTML string
    print("\nReplacing blocks with references in HTML string...")
    # Prepare all replacements (from end to start to avoid index shifting)
    replacements = []
    for block in extracted_blocks:
        reference_html = f"""
<div class="action-reference" data-type="{block['type']}" data-number="{block['number']}">
    <p><strong>📁 {block['type'].title()} {block['number']}</strong></p>
    <p>Content extracted to: <a href="{block['filename']}">{block['filename']}</a></p>
    <details>
        <summary>View inline (click to expand)</summary>
        <iframe src="{block['filename']}" width="100%" height="400" frameborder="1"></iframe>
    </details>
</div>
"""
        replacements.append((block['start'], block['end'], reference_html))
    # Sort replacements from end to start
    replacements.sort(reverse=True, key=lambda x: x[0])
    modified_html = content
    for start, end, ref_html in replacements:
        modified_html = modified_html[:start] + ref_html + modified_html[end:]

    # Write the modified HTML
    print(f"\nWriting modified HTML to: {output_file}")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(modified_html)

    print("\n✓ Extraction complete!")
    print(f"✓ Created {len(extracted_blocks)} fragment files")
    print(f"✓ Modified HTML saved to: {output_file}")


if __name__ == "__main__":
    main()

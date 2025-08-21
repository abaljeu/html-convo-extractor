#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HTML to Markdown Converter with File References

This program converts the original HTML conversation file to markdown format
and replaces Action/Output blocks with [[]] references to the extracted
.sh and .md files.

Usage: python html_to_markdown_with_refs.py input.html output.md
       python html_to_markdown_with_refs.py output.html conversation.md
"""

import re
import os
import sys
import html
from bs4 import BeautifulSoup
from pathlib import Path

# Ensure UTF-8 encoding for Windows - MUST be before other imports
if os.name == 'nt':  # Windows
    import io
    # Only wrap if not already wrapped
    if not isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if not isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def extract_conversation_content(html_content):
    """Extract the main conversation content from the HTML file."""
    
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Find the main conversation container
    conversation = soup.find('div', class_='conversation')
    if not conversation:
        return False, "No conversation container found"
    
    # Find all statements (user and assistant messages)
    statements = conversation.find_all('div', class_='statement')
    if not statements:
        return False, "No conversation statements found"
    
    return True, statements

def convert_html_tags_to_markdown(content):
    """Convert HTML tags to appropriate markdown equivalents."""
    
    soup = BeautifulSoup(content, 'html.parser')
    
    # Define HTML to Markdown conversion mappings
    tag_conversions = {
        # Inline formatting
        'code': {
            'inline': "`{}`",
            'multiline': "\n```\n{}\n```\n"
        },
        'strong': {
            'inline': "**{}**",
            'multiline': "**{}**"
        },
        'b': {
            'inline': "**{}**",
            'multiline': "**{}**"
        },
        'em': {
            'inline': "*{}*",
            'multiline': "*{}*"
        },
        'i': {
            'inline': "*{}*",
            'multiline': "*{}*"
        },
        'del': {
            'inline': "~~{}~~",
            'multiline': "~~{}~~"
        },
        's': {
            'inline': "~~{}~~",
            'multiline': "~~{}~~"
        },
        'kbd': {
            'inline': "`{}`",
            'multiline': "`{}`"
        }
    }
    
    # Process each tag type
    for tag_name, converters in tag_conversions.items():
        tags = soup.find_all(tag_name)
        
        for tag in tags:
            text_content = tag.get_text()
            
            # Determine if content should be treated as multiline
            if tag_name == 'code' and '\n' in text_content.strip():
                # Multi-line code block
                template = converters['multiline']
                markdown_replacement = template.format(text_content.strip())
            else:
                # Inline formatting
                template = converters['inline']
                markdown_replacement = template.format(text_content)
            
            # Replace the tag with markdown
            tag.replace_with(markdown_replacement)
    
    return str(soup)

def extract_role_and_content(statement):
    """Extract the role (User/Assistant) and content from a statement, processing inline."""
    
    # Find the role label
    role_label = statement.find('ghd-role-label')
    if role_label:
        role_tag = role_label.find('span', class_='regular')
        if role_tag:
            role_text = role_tag.get_text().strip()
            # Clean up role text
            if '✨ Assistant' in role_text:
                role = 'Assistant'
            elif 'User' in role_text:
                role = 'User'
            else:
                role = role_text
        else:
            role = 'Unknown'
    else:
        role = 'Unknown'
    
    # Find the responses div which contains the actual content
    responses_div = statement.find('div', class_='responses')
    if not responses_div:
        return role, ''
    
    # Extract content by walking through the structure in order
    content_parts = []
    action_counter = 1
    
    # Find the main markdown content container
    markdown_container = responses_div.find('ghd-rich-content-markdown')
    if not markdown_container:
        return role, ''
    
    # Process all direct children to maintain order
    for child in markdown_container.find_all(['ghd-chunk-record', 'details'], recursive=False):
        
        # Handle regular markdown content (explanatory prose)
        if child.name == 'ghd-chunk-record':
            html_renderer = child.find('ghd-html-renderer', class_='formatted-content')
            if html_renderer:
                # Convert HTML tags to markdown before extracting text
                html_content = str(html_renderer)
                converted_content = convert_html_tags_to_markdown(html_content)
                converted_soup = BeautifulSoup(converted_content, 'html.parser')
                text_content = converted_soup.get_text().strip()
                if text_content:
                    content_parts.append(text_content)
        
        # Handle action/output blocks
        elif child.name == 'details' and 'tool-chunk' in child.get('class', []):
            summary = child.find('summary')
            if summary:
                header_div = summary.find('div', class_='header')
                if header_div:
                    header_text = header_div.get_text().strip()
                    content_parts.append("")
                    if 'Action' in header_text and 'output' not in header_text.lower():
                        # This is an action block
                        content_parts.append(f"[[scripts/action_{action_counter}.sh]]")
                    elif 'Action output' in header_text:
                        # This is an output block  
                        content_parts.append(f"[[output_{action_counter}.md]]")
                        action_counter += 1
                    content_parts.append("")
    
    return role, '\n'.join(content_parts)

def convert_to_markdown(statements):
    """Convert conversation statements to markdown format."""
    
    markdown_parts = []
    
    for statement in statements:
        role, content = extract_role_and_content(statement)
        
        if not content.strip():
            continue
        
        # Add role header
        if role == 'User':
            markdown_parts.append(f"## User\n\n{content}\n")
        elif role == 'Assistant':
            markdown_parts.append(f"## Assistant\n\n{content}\n")
        else:
            markdown_parts.append(f"## {role}\n\n{content}\n")
    
    return '\n'.join(markdown_parts)

def add_header_and_metadata(markdown_content, original_filename):
    """Add header and metadata to the markdown content."""
    
    header = f"""# AI Assistant Conversation

*Generated from: {original_filename}*

This conversation has been converted to markdown format with references to extracted action scripts and output files.

**Legend:**
- `[[action_N.sh]]` - Reference to extracted shell script from Action N
- `[[output_N.md]]` - Reference to extracted output markdown from Output N

---

"""
    
    return header + markdown_content

def clean_markdown_content(content):
    """Clean up the markdown content for more compact formatting."""
    
    # Fix common formatting issues
    content_fixes = {
        r'\n\s*\n\s*\n+': '\n\n',              # Remove excessive blank lines (keep max 1)
        r'\[\[\s+': '[[',                       # Remove spaces after [[
        r'\s+\]\]': ']]',                       # Remove spaces before ]]
        r'\n\n\[\[scripts/action_': '\n[[scripts/action_',  # Remove blank line before action
        r'\]\]\n\n\[\[output_': ']]\n[[output_',  # Remove blank line between action and output
        r'\]\]\n\n([A-Z])': ']]\n\n\\1',        # Keep blank line after output before next paragraph
    }
    
    for pattern, replacement in content_fixes.items():
        content = re.sub(pattern, replacement, content)
    
    return content.strip() + '\n'

def convert_html_to_markdown_with_refs(input_file, output_file, verbose=True):
    """
    Convert HTML conversation file to markdown with file references.
    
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
        # Read the HTML file
        with open(input_file, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        if verbose:
            print(f"📖 Reading HTML file: {input_file}")
        
        # Extract conversation content
        success, result = extract_conversation_content(html_content)
        if not success:
            return False, result
        
        statements = result
        
        if verbose:
            print(f"✓ Found {len(statements)} conversation statements")
        
        # Convert to markdown
        markdown_content = convert_to_markdown(statements)
        
        # Add header and metadata
        final_markdown = add_header_and_metadata(markdown_content, Path(input_file).name)
        
        # Clean up the content
        final_markdown = clean_markdown_content(final_markdown)
        
        # Write the output file
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(final_markdown)
        
        if verbose:
            # Count references
            action_refs = len(re.findall(r'\[\[action_\d+\.sh\]\]', final_markdown))
            output_refs = len(re.findall(r'\[\[output_\d+\.md\]\]', final_markdown))
            
            print(f"✓ Markdown created successfully!")
            print(f"✓ Output written to: {output_file}")
            print(f"✓ Found {action_refs} action script references")
            print(f"✓ Found {output_refs} output file references")
        
        return True, f"Successfully converted to {output_file}"
        
    except Exception as e:
        return False, f"Error during conversion: {str(e)}"

def analyze_html_file(html_file):
    """Analyze the HTML file and show what will be converted."""
    
    print(f"Analyzing: {html_file}")
    print("=" * 50)
    
    try:
        with open(html_file, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        return False, f"Error reading file: {e}"
    
    # Extract conversation
    success, result = extract_conversation_content(content)
    
    if not success:
        print(f"❌ {result}")
        return False, result
    
    statements = result
    
    print(f"✓ Found conversation content")
    print(f"✓ Total statements: {len(statements)}")
    
    # Count different types
    user_count = 0
    assistant_count = 0
    action_refs = 0
    output_refs = 0
    
    for statement in statements:
        role, content = extract_role_and_content(statement)
        if role == 'User':
            user_count += 1
        elif role == 'Assistant':
            assistant_count += 1
        
        action_refs += len(re.findall(r'action_\d+\.sh', content))
        output_refs += len(re.findall(r'output_\d+\.md', content))
    
    print(f"✓ User messages: {user_count}")
    print(f"✓ Assistant messages: {assistant_count}")
    print(f"✓ Action script references: {action_refs}")
    print(f"✓ Output file references: {output_refs}")
    
    return True, statements

def main():
    if len(sys.argv) != 3:
        print("Usage: python html_to_markdown_with_refs.py input.html output.md")
        print("Example: python html_to_markdown_with_refs.py output.html conversation.md")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' does not exist")
        sys.exit(1)
    
    # Analyze the file first
    success, result = analyze_html_file(input_file)
    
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
    success, message = convert_html_to_markdown_with_refs(input_file, output_file, verbose=True)
    
    if not success:
        print(f"Error: {message}")
        sys.exit(1)

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Complete HTML Conversation Processor

This program takes an original HTML conversation file and generates all outputs:
1. Extract action and output fragments (HTML)
2. Convert action fragments to shell scripts
3. Convert output fragments to markdown files
4. Generate a master markdown with [[]] references

Usage: python process_conversation.py input.html [output_dir]
       python process_conversation.py "Task - Train AI Assistant.html"
"""

import os
import sys
from pathlib import Path

# Ensure UTF-8 encoding for Windows - MUST be before other imports
if os.name == 'nt':  # Windows
    import io
    # Only wrap if not already wrapped
    if not isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if not isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Import our existing modules
from extract_actions import analyze_html_structure, extract_action_blocks, create_fragment_files
from extract_script import extract_sh_from_html
from output_to_markdown import convert_output_to_markdown
from html_to_markdown_with_refs import convert_html_to_markdown_with_refs

def process_complete_conversation(input_html_file, output_dir=None, verbose=True):
    """
    Complete processing pipeline for HTML conversation files.
    
    Args:
        input_html_file (str): Path to the original HTML conversation file
        output_dir (str): Output directory (defaults to same directory as input)
        verbose (bool): Whether to print progress messages
    
    Returns:
        tuple: (success: bool, results: dict)
    """
    
    if not os.path.exists(input_html_file):
        return False, {"error": f"Input file '{input_html_file}' does not exist"}
    
    # Setup output directory
    if output_dir is None:
        output_dir = os.path.dirname(input_html_file) or "."
    
    fragments_dir = os.path.join(output_dir, "fragments")
    scripts_dir = os.path.join(output_dir, "scripts")
    
    # Ensure directories exist
    os.makedirs(fragments_dir, exist_ok=True)
    os.makedirs(scripts_dir, exist_ok=True)
    
    results = {
        "input_file": input_html_file,
        "output_dir": output_dir,
        "fragments_dir": fragments_dir,
        "scripts_dir": scripts_dir,
        "action_fragments": [],
        "output_fragments": [],
        "shell_scripts": [],
        "output_markdowns": [],
        "master_markdown": None,
        "errors": []
    }
    
    if verbose:
        print("🔄 Starting complete conversation processing...")
        print(f"📂 Input: {input_html_file}")
        print(f"📂 Output directory: {output_dir}")
        print(f"📂 Fragments directory: {fragments_dir}")
        print(f"📂 Scripts directory: {scripts_dir}")
        print()
    
    # Step 1: Extract action and output fragments
    if verbose:
        print("1️⃣ Extracting action and output fragments...")
    
    try:
        # Use the analyze_html_structure function to extract blocks
        soup, extracted_blocks, assistant_section = analyze_html_structure(input_html_file)
        
        if not extracted_blocks:
            results["errors"].append("No action/output blocks found in HTML file")
            return False, results
        
        # Create fragment files
        create_fragment_files(extracted_blocks, fragments_dir)
        
        # Build lists of created files
        action_files = []
        output_files = []
        
        for block in extracted_blocks:
            file_path = os.path.join(fragments_dir, block['filename'])
            if block['type'] == 'action':
                action_files.append(file_path)
            elif block['type'] == 'output':
                output_files.append(file_path)
        
        results["action_fragments"] = action_files
        results["output_fragments"] = output_files
        
        if verbose:
            print(f"   ✓ Created {len(action_files)} action fragments")
            print(f"   ✓ Created {len(output_files)} output fragments")
    
    except Exception as e:
        results["errors"].append(f"Step 1 error: {str(e)}")
        return False, results
    
    # Step 2: Convert action fragments to shell scripts
    if verbose:
        print("\n2️⃣ Converting action fragments to shell scripts...")
    
    shell_scripts = []
    for action_file in action_files:
        try:
            # Extract number from filename (e.g., "action_1.html" -> "1")
            base_name = Path(action_file).stem  # "action_1"
            script_name = f"{base_name}.sh"
            script_path = os.path.join(scripts_dir, script_name)
            
            success, message = extract_sh_from_html(action_file, script_path, verbose=False)
            if success:
                shell_scripts.append(script_path)
                if verbose:
                    print(f"   ✓ {script_name}")
            else:
                results["errors"].append(f"Script extraction failed for {action_file}: {message}")
        
        except Exception as e:
            results["errors"].append(f"Step 2 error for {action_file}: {str(e)}")
    
    results["shell_scripts"] = shell_scripts
    
    if verbose:
        print(f"   ✓ Created {len(shell_scripts)} shell scripts")
    
    # Step 3: Convert output fragments to markdown files
    if verbose:
        print("\n3️⃣ Converting output fragments to markdown files...")
    
    output_markdowns = []
    for output_file in output_files:
        try:
            # Extract number from filename (e.g., "output_1.html" -> "1")
            base_name = Path(output_file).stem  # "output_1"
            md_name = f"{base_name}.md"
            md_path = os.path.join(output_dir, md_name)
            
            success, message = convert_output_to_markdown(output_file, md_path, verbose=False)
            if success:
                output_markdowns.append(md_path)
                if verbose:
                    print(f"   ✓ {md_name}")
            else:
                results["errors"].append(f"Markdown conversion failed for {output_file}: {message}")
        
        except Exception as e:
            results["errors"].append(f"Step 3 error for {output_file}: {str(e)}")
    
    results["output_markdowns"] = output_markdowns
    
    if verbose:
        print(f"   ✓ Created {len(output_markdowns)} output markdown files")
    
    # Step 4: Generate master markdown with [[]] references
    if verbose:
        print("\n4️⃣ Generating master markdown with file references...")
    
    try:
        # Generate master markdown filename
        input_stem = Path(input_html_file).stem
        master_md_name = f"{input_stem}_conversation.md"
        master_md_path = os.path.join(output_dir, master_md_name)
        
        success, message = convert_html_to_markdown_with_refs(input_html_file, master_md_path, verbose=False)
        if success:
            results["master_markdown"] = master_md_path
            if verbose:
                print(f"   ✓ {master_md_name}")
        else:
            results["errors"].append(f"Master markdown generation failed: {message}")
    
    except Exception as e:
        results["errors"].append(f"Step 4 error: {str(e)}")
    
    # Final summary
    if verbose:
        print("\n📊 Processing Summary:")
        print("=" * 40)
        print(f"✓ Action fragments: {len(results['action_fragments'])}")
        print(f"✓ Output fragments: {len(results['output_fragments'])}")
        print(f"✓ Shell scripts: {len(results['shell_scripts'])}")
        print(f"✓ Output markdowns: {len(results['output_markdowns'])}")
        print(f"✓ Master markdown: {'Yes' if results['master_markdown'] else 'No'}")
        
        if results["errors"]:
            print(f"❌ Errors: {len(results['errors'])}")
            for error in results["errors"]:
                print(f"   - {error}")
        else:
            print("🎉 All processing completed successfully!")
    
    # Return success if we have no critical errors
    has_critical_errors = any("Step 1" in error or "Step 4" in error for error in results["errors"])
    return not has_critical_errors, results

def analyze_html_file(html_file):
    """Analyze the HTML file and show what will be processed."""
    
    print(f"📋 Analyzing: {html_file}")
    print("=" * 60)
    
    if not os.path.exists(html_file):
        print(f"❌ File does not exist: {html_file}")
        return False
    
    try:
        with open(html_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Import and use the analysis function from extract_actions
        from extract_actions import find_assistant_section
        
        success, assistant_section = find_assistant_section(content)
        if not success:
            print(f"❌ {assistant_section}")
            return False
        
        # Count action/output blocks
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(assistant_section, 'html.parser')
        
        action_blocks = soup.find_all('details', class_='tool-chunk')
        action_count = 0
        output_count = 0
        
        for block in action_blocks:
            summary = block.find('summary')
            if summary:
                header_text = summary.get_text()
                if 'Action' in header_text and 'output' not in header_text.lower():
                    action_count += 1
                elif 'Action output' in header_text:
                    output_count += 1
        
        print(f"✓ HTML file is valid")
        print(f"✓ Found assistant section")
        print(f"✓ Action blocks: {action_count}")
        print(f"✓ Output blocks: {output_count}")
        print(f"✓ Total fragments to extract: {action_count + output_count}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error analyzing file: {str(e)}")
        return False

def main():
    if len(sys.argv) < 2:
        print("Usage: python process_conversation.py input.html [output_dir]")
        print("Example: python process_conversation.py \"Task - Train AI Assistant.html\"")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    
    # Analyze the file first
    if not analyze_html_file(input_file):
        sys.exit(1)
    
    # Ask for confirmation
    print(f"\n🚀 Process conversation from: {input_file}")
    if output_dir:
        print(f"📂 Output directory: {output_dir}")
    else:
        print(f"📂 Output directory: {os.path.dirname(input_file) or '.'} (same as input)")
    
    response = input("\nContinue? (y/N): ").strip().lower()
    
    if response != 'y':
        print("Aborted.")
        sys.exit(0)
    
    # Process the conversation
    success, results = process_complete_conversation(input_file, output_dir, verbose=True)
    
    if not success:
        print(f"\n❌ Processing failed!")
        sys.exit(1)
    
    print(f"\n🎯 All files generated in: {results['output_dir']}")

if __name__ == "__main__":
    main()

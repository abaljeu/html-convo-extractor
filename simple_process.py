#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simple HTML Conversation Processor

This program chains together all the conversation processing steps.
"""

import os
import sys

# Ensure UTF-8 encoding for Windows - MUST be before other imports
if os.name == 'nt':  # Windows
    import io
    if not isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if not isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from pathlib import Path

# Add the directory containing this script to Python path for imports
script_dir = Path(__file__).parent.absolute()
if str(script_dir) not in sys.path:
    sys.path.insert(0, str(script_dir))

def run_extract_actions(input_file, output_dir, project_dir):
    """Run the extract_actions module"""
    print("1️⃣ Extracting action and output fragments...")
    
    try:
        # Add project directory to Python path
        sys.path.insert(0, project_dir)
        from extract_actions import analyze_html_structure, create_fragment_files
        
        content, extracted_blocks = analyze_html_structure(input_file)
        
        if not extracted_blocks:
            print("   ❌ No action/output blocks found")
            return [], []
        
        fragments_dir = os.path.join(output_dir, "fragments")
        create_fragment_files(extracted_blocks, fragments_dir)
        
        action_files = []
        output_files = []
        
        for block in extracted_blocks:
            file_path = os.path.join(fragments_dir, block['filename'])
            if block['type'] == 'action':
                action_files.append(file_path)
            elif block['type'] == 'output':
                output_files.append(file_path)
        
        print(f"   ✓ Created {len(action_files)} action fragments")
        print(f"   ✓ Created {len(output_files)} output fragments")
        
        return action_files, output_files
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return [], []

def run_extract_scripts(action_files, output_dir, project_dir):
    """Convert action fragments to shell scripts"""
    print("\n2️⃣ Converting action fragments to shell scripts...")
    
    try:
        # Add project directory to Python path
        sys.path.insert(0, project_dir)
        from extract_script import extract_sh_from_html
        
        scripts_dir = os.path.join(output_dir, "scripts")
        os.makedirs(scripts_dir, exist_ok=True)
        
        shell_scripts = []
        
        for action_file in action_files:
            base_name = Path(action_file).stem  # "action_1"
            script_name = f"{base_name}.sh"
            script_path = os.path.join(scripts_dir, script_name)
            
            success, message = extract_sh_from_html(action_file, script_path, verbose=False)
            if success:
                shell_scripts.append(script_path)
                print(f"   ✓ {script_name}")
            else:
                print(f"   ❌ {script_name}: {message}")
        
        return shell_scripts
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return []

def run_convert_outputs(output_files, output_dir, project_dir):
    """Convert output fragments to markdown"""
    print("\n3️⃣ Converting output fragments to markdown...")
    
    try:
        # Add project directory to Python path
        sys.path.insert(0, project_dir)
        from output_to_markdown import convert_output_to_markdown
        
        output_markdowns = []
        
        for output_file in output_files:
            base_name = Path(output_file).stem  # "output_1"
            md_name = f"{base_name}.md"
            md_path = os.path.join(output_dir, md_name)
            
            success, message = convert_output_to_markdown(output_file, md_path, verbose=False)
            if success:
                output_markdowns.append(md_path)
                print(f"   ✓ {md_name}")
            else:
                print(f"   ❌ {md_name}: {message}")
        
        return output_markdowns
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return []

def run_create_master_markdown(input_file, output_dir, project_dir):
    """Create master markdown with file references"""
    print("\n4️⃣ Creating master markdown with file references...")
    
    try:
        # Add project directory to Python path
        sys.path.insert(0, project_dir)
        from html_to_markdown_with_refs import convert_html_to_markdown_with_refs
        
        input_stem = Path(input_file).stem
        master_md_name = f"{input_stem}_conversation.md"
        master_md_path = os.path.join(output_dir, master_md_name)
        
        success, message = convert_html_to_markdown_with_refs(input_file, master_md_path, verbose=False)
        if success:
            print(f"   ✓ {master_md_name}")
            return master_md_path
        else:
            print(f"   ❌ {message}")
            return None
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None

def main():
    if len(sys.argv) < 2:
        print("Usage: python simple_process.py input.html [output_dir] [project_dir]")
        print("Example: python simple_process.py \"Task - Train AI Assistant.html\"")
        print("Example: python simple_process.py \"Task - Train AI Assistant.html\" ./output ./project")
        sys.exit(1)
    
    input_file = sys.argv[1]
    # Always use ./temp for intermediates
    temp_dir = os.path.abspath("./temp")
    os.makedirs(temp_dir, exist_ok=True)

    # Final output: output/example and output/example/scripts
    input_stem = Path(input_file).stem
    final_output_dir = os.path.abspath(os.path.join("output", input_stem))
    final_scripts_dir = os.path.join(final_output_dir, "scripts")
    os.makedirs(final_output_dir, exist_ok=True)
    os.makedirs(final_scripts_dir, exist_ok=True)

    # Project dir is where this script lives
    project_dir = os.path.dirname(__file__) or "."

    if not os.path.exists(input_file):
        print(f"❌ File does not exist: {input_file}")
        sys.exit(1)

    if not os.path.exists(project_dir):
        print(f"❌ Project directory does not exist: {project_dir}")
        sys.exit(1)

    print(f"🚀 Processing: {input_file}")
    print(f"📂 Temp directory: {temp_dir}")
    print(f"📂 Final output directory: {final_output_dir}")
    print(f"🔧 Project directory: {project_dir}")
    print()

    # Step 1: Extract fragments to temp
    action_files, output_files = run_extract_actions(input_file, temp_dir, project_dir)
    if not action_files and not output_files:
        print("❌ No fragments extracted. Stopping.")
        sys.exit(1)


    # Generate scripts in final/scripts using fragments from temp_dir
    shell_scripts = run_extract_scripts(action_files, final_output_dir, project_dir)

    # Step 3: Convert outputs to markdown in final_output_dir using fragments from temp_dir
    output_markdowns = run_convert_outputs(output_files, final_output_dir, project_dir)

    # Step 4: Create master markdown in final_output_dir
    master_markdown = run_create_master_markdown(input_file, final_output_dir, project_dir)

    # Summary
    print("\n📊 Processing Summary:")
    print("=" * 40)
    print(f"✓ Action fragments: {len(action_files)}")
    print(f"✓ Output fragments: {len(output_files)}")
    print(f"✓ Shell scripts: {len(shell_scripts)}")
    print(f"✓ Output markdowns: {len(output_markdowns)}")
    print(f"✓ Master markdown: {'Yes' if master_markdown else 'No'}")
    print(f"\n🎯 Files created in: {final_output_dir}")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Batch HTML to Shell Script Extractor

This program processes multiple HTML action files and extracts clean shell scripts
from each one, creating corresponding .sh files.

Usage: python batch_extract.py [input_directory] [output_directory]
       python batch_extract.py fragments/ scripts/
       python batch_extract.py  (processes current directory)
"""

import os
import sys
import glob
from pathlib import Path
from extract_script import extract_sh_from_html

def find_action_files(directory="."):
    """Find all action_*.html files in the specified directory."""
    
    pattern = os.path.join(directory, "action_*.html")
    action_files = glob.glob(pattern)
    action_files.sort()  
    
    return action_files
def extract_sh_from_action(action_file, output_dir):
    """Extract script from a single action file using the extract_script module."""
    
    action_name = Path(action_file).stem  # e.g., "action_2"
    output_file = os.path.join(output_dir, f"{action_name}.sh")
    
    try:
        success, message = extract_sh_from_html(action_file, output_file, verbose=False)
        return success, output_file, None if success else message
    
    except Exception as e:
        return False, output_file, str(e)

def main():
    if len(sys.argv) == 1:
        input_dir = "."
        output_dir = "scripts"
    elif len(sys.argv) == 2:
        input_dir = sys.argv[1]
        output_dir = "scripts"
    elif len(sys.argv) == 3:
        input_dir = sys.argv[1]
        output_dir = sys.argv[2]
    else:
        print("Usage: python batch_extract.py [input_directory] [output_directory]")
        sys.exit(1)
    
    action_files = find_action_files(input_dir)
    
    if not action_files:
        print(f"No action_*.html files found in '{input_dir}'")
        sys.exit(1)
    
    print(f"Found {len(action_files)} action files:")
    for i, file in enumerate(action_files, 1):
        print(f"  {i}. {Path(file).name}")
    
    os.makedirs(output_dir, exist_ok=True)
    print(f"\nOutput directory: {output_dir}")
    
    response = input(f"\nProcess {len(action_files)} files? (y/N): ").strip().lower()
    if response != 'y':
        print("Aborted.")
        sys.exit(0)
    
    print("\nProcessing files...")
    print("=" * 50)
    
    successful = 0
    failed = 0
    
    for action_file in action_files:
        action_name = Path(action_file).name
        print(f"Processing: {action_name}")
        
        success, output_file, error = extract_sh_from_action(action_file, output_dir)
        
        if success:
            print(f"  ✓ Created: {Path(output_file).name}")
            successful += 1
        else:
            print(f"  ❌ Failed: {error}")
            failed += 1
        
        print()
    
    print("=" * 50)
    print(f"Processing complete!")
    print(f"  ✓ Successful: {successful}")
    print(f"  ❌ Failed: {failed}")
    print(f"  📁 Output directory: {output_dir}")

if __name__ == "__main__":
    main()

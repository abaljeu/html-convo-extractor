#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Batch Output to Markdown Converter

This program converts all output*.html files to corresponding markdown files
using the output_to_markdown module.

Usage: python batch_output_convert.py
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

import glob
from pathlib import Path
from output_to_markdown import convert_output_to_markdown

def find_output_files(base_dir="."):
    """Find all output*.html files in the fragments directory."""
    
    fragments_dir = os.path.join(base_dir, "fragments")
    if not os.path.exists(fragments_dir):
        return []
    
    pattern = os.path.join(fragments_dir, "output_*.html")
    output_files = glob.glob(pattern)
    
    def get_number(filename):
        try:
            basename = os.path.basename(filename)
            number_str = basename.replace("output_", "").replace(".html", "")
            return int(number_str)
        except ValueError:
            return 999  # Put invalid files at the end
    
    output_files.sort(key=get_number)
    return output_files

def convert_output_batch(output_files, output_dir="."):
    """Convert multiple output HTML files to markdown."""
    
    results = []
    
    for html_file in output_files:
        # Generate output filename
        basename = os.path.basename(html_file)
        md_name = basename.replace(".html", ".md")
        md_file = os.path.join(output_dir, md_name)
        
        print(f"Converting: {basename} -> {md_name}")
        
        # Convert using the output_to_markdown module
        success, message = convert_output_to_markdown(html_file, md_file, verbose=False)
        
        if success:
            print(f"  ✓ {message}")
        else:
            print(f"  ❌ {message}")
        
        results.append((html_file, md_file, success, message))
    
    return results

def main():
    print("Batch Output to Markdown Converter")
    print("=" * 40)
    
    output_files = find_output_files(".")
    
    if not output_files:
        print("No output*.html files found in fragments/ directory")
        return
    
    print(f"Found {len(output_files)} output files:")
    for i, file in enumerate(output_files, 1):
        basename = os.path.basename(file)
        print(f"  {i:2d}. {basename}")
    
    print()
    
    response = input(f"Convert all {len(output_files)} files to markdown? (y/N): ").strip().lower()
    
    if response != 'y':
        print("Aborted.")
        return
    
    print("\nStarting conversion...")
    print("-" * 30)
    
    results = convert_output_batch(output_files)
    
    print("\nConversion Summary:")
    print("-" * 30)
    
    successful = [r for r in results if r[2]]
    failed = [r for r in results if not r[2]]
    
    print(f"✓ Successful: {len(successful)}")
    print(f"❌ Failed: {len(failed)}")
    
    if failed:
        print("\nFailed conversions:")
        for html_file, md_file, success, message in failed:
            basename = os.path.basename(html_file)
            print(f"  - {basename}: {message}")
    
    if successful:
        print(f"\nGenerated markdown files:")
        for html_file, md_file, success, message in successful:
            md_basename = os.path.basename(md_file)
            print(f"  - {md_basename}")

if __name__ == "__main__":
    main()

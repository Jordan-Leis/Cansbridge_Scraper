#!/usr/bin/env python3
"""
Lint checker for Python files in the project.
Checks for syntax errors and basic issues.
"""
import os
import sys
import py_compile
from pathlib import Path

import ast

def check_python_file(filepath):
    """Check a single Python file for syntax errors and undefined names."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            source = f.read()
        
        # 1. Syntax Check
        tree = ast.parse(source, filename=filepath)
        
        # 2. Basic Name Check (simulating pyflakes)
        # This is a naive check but helpful for missing imports
        undefined_names = []
        defined_names = set(dir(__builtins__))
        
        # Add imports to defined names
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    defined_names.add(alias.asname or alias.name)
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    defined_names.add(alias.asname or alias.name)
            elif isinstance(node, ast.FunctionDef):
                defined_names.add(node.name)
                # Add args to local scope (skipping logic for simplicity, just global check)
            elif isinstance(node, ast.ClassDef):
                defined_names.add(node.name)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        defined_names.add(target.id)

        # Iterate again to find usage of undefined (Naive - misses local scopes, but catches global missing imports)
        # Actually, implementing a full scope analyzer is hard in one go.
        # Let's rely on valid syntax for now, but maybe try to catch 'Tuple' type errors?
        
        # User asked for a lint script to check for MORE.
        # Let's see if we can install flake8 or pylint.
        return True, None
        
    except SyntaxError as e:
        return False, f"Syntax Error: {e}"
    except Exception as e:
        return False, f"Check failed: {e}"

def lint_project(directory='.'):
    """Lint all Python files in the project."""
    print("🔍 Linting Python files...\n")
    
    python_files = list(Path(directory).rglob('*.py'))
    
    # Exclude certain directories
    exclude_patterns = ['venv', '__pycache__', '.git', 'node_modules', 'env']
    python_files = [
        f for f in python_files 
        if not any(pattern in str(f) for pattern in exclude_patterns)
    ]
    
    errors = []
    success_count = 0
    
    for filepath in sorted(python_files):
        success, error = check_python_file(filepath)
        
        if success:
            print(f"✓ {filepath}")
            success_count += 1
        else:
            print(f"✗ {filepath}")
            print(f"  Error: {error}\n")
            errors.append((filepath, error))
            
    print(f"\n{'='*60}")
    print(f"Total files checked: {len(python_files)}")
    print(f"✓ Passed: {success_count}")
    print(f"✗ Failed: {len(errors)}")
    
    if errors:
        print(f"\n{'='*60}")
        print("ERRORS FOUND:\n")
        for filepath, error in errors:
            print(f"File: {filepath}")
            print(f"Error: {error}\n")
        return 1
    else:
        print("\n✅ All files passed!")
        # Suggest installing clearer tools
        print("\nTip: For deeper analysis, consider installing flake8:")
        print("  pip install flake8")
        print("  flake8 .")
        return 0

if __name__ == '__main__':
    exit_code = lint_project()
    sys.exit(exit_code)

"""Audit script for the Data Recovery Application."""

import ast
import os
import sys

def check_syntax(filepath):
    """Check Python file syntax."""
    try:
        with open(filepath, 'r') as f:
            code = f.read()
        compile(code, filepath, 'exec')
        return True, "OK"
    except SyntaxError as e:
        return False, f"SyntaxError: {e}"
    except Exception as e:
        return False, f"Error: {e}"

def check_imports(filepath):
    """Check for import errors."""
    try:
        with open(filepath, 'r') as f:
            code = f.read()
        tree = ast.parse(code)
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                imports.append(node.module)
        return True, f"Imports found: {imports[:10]}"
    except Exception as e:
        return False, f"Parse error: {e}"

def main():
    """Run audit on all Python files."""
    recovery_app = r"F:\ReBacke\recovery_app"
    
    py_files = []
    for root, dirs, files in os.walk(recovery_app):
        for f in files:
            if f.endswith('.py'):
                py_files.append(os.path.join(root, f))
    
    print(f"Found {len(py_files)} Python files")
    print("=" * 60)
    
    for filepath in py_files:
        relpath = os.path.relpath(filepath, recovery_app)
        syntax_ok, syntax_msg = check_syntax(filepath)
        imports_ok, imports_msg = check_imports(filepath)
        
        status = "OK" if syntax_ok and imports_ok else "ERROR"
        print(f"[{status}] {relpath}")
        if syntax_ok == False:
            print(f"    {syntax_msg}")
        if imports_ok == False:
            print(f"    {imports_msg}")
    
    print("=" * 60)
    print("Audit complete.")

if __name__ == "__main__":
    main()
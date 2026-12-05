"""
Author: Moussa Diallo
License: MIT
Description: Extracts SECRET_KEY and the DATABASES 'default' settings from a
             Django settings.py into .env format (NAME=value lines).
"""

import ast
import os


def extract_secret_and_database(file_path, output_path=".env"):
    """Write the secrets found in file_path to output_path. Returns the names extracted."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"{file_path} not found.")

    with open(file_path, "r") as f:
        tree = ast.parse(f.read(), filename=file_path)

    found = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            continue

        # literal_eval only accepts plain values, so nothing in the file is ever executed
        try:
            value = ast.literal_eval(node.value)
        except ValueError:
            continue

        if target.id == "SECRET_KEY" and isinstance(value, str):
            found["SECRET_KEY"] = value
        elif target.id == "DATABASES" and isinstance(value, dict):
            for key, val in value.get("default", {}).items():
                if isinstance(val, (str, int)):
                    found[f"DATABASE_{key.upper()}"] = val

    if not found:
        raise ValueError(f"No SECRET_KEY or DATABASES found in {file_path}")

    with open(output_path, "w") as f:
        for name, value in found.items():
            f.write(f"{name}={value}\n")

    return list(found)

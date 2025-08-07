#!/usr/bin/env python3
"""
Script to generate LLM input from project structure.
Respects ignore patterns and include lists with glob pattern support.
All LLM-related files are stored in the 'llm' folder.
"""

import os
import fnmatch
import argparse
from pathlib import Path
from typing import List, Set
import glob


class LLMInputGenerator:
    def __init__(self, project_path: str = ".", llm_folder: str = "llm"):
        self.project_path = Path(project_path).resolve()
        self.llm_folder = self.project_path / llm_folder
        self.ignore_file = self.llm_folder / "llm_ignore.txt"
        self.include_file = self.llm_folder / "llm_include.txt"
        self.output_file = self.llm_folder / "llm_output.txt"

        # Create llm folder if it doesn't exist
        self.llm_folder.mkdir(exist_ok=True)

        self.ignore_patterns = self._load_ignore_patterns()
        self.include_patterns = self._load_include_patterns()

    def _load_ignore_patterns(self) -> List[str]:
        """Load ignore patterns from ignore file."""
        patterns = []

        if self.ignore_file.exists():
            with open(self.ignore_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        patterns.append(line)
        else:
            # Create default ignore file
            self._create_default_ignore_file()

        # Default ignore patterns
        default_patterns = [
            '.git/*',
            '.git',
            '__pycache__/*',
            '*.pyc',
            '*.pyo',
            '*.pyd',
            '.Python',
            'env/*',
            'venv/*',
            '.env',
            '.venv/*',
            'node_modules/*',
            '.DS_Store',
            'Thumbs.db',
            '*.log',
            'llm/*',  # Ignore the llm folder itself
        ]

        return patterns + default_patterns

    def _create_default_ignore_file(self):
        """Create a default ignore file with common patterns."""
        default_content = """# LLM Ignore Patterns
# This file contains patterns for files and directories to ignore
# when generating LLM input. One pattern per line.
# Lines starting with # are comments.
# Supports glob patterns like *, ?, [abc], etc.

# Version control
.git
.svn
.hg

# Python
__pycache__
*.pyc
*.pyo
*.pyd
.Python
env
venv
.env
.venv
*.egg-info

# Node.js
node_modules
npm-debug.log

# IDE and editor files
.vscode
.idea
*.swp
*.swo
*~

# OS files
.DS_Store
Thumbs.db

# Build directories
build
dist
target

# Log files
*.log

# Database files
*.db
*.sqlite
*.sqlite3

# Media files (usually binary)
*.jpg
*.jpeg
*.png
*.gif
*.mp4
*.mp3
*.avi

# Archive files
*.zip
*.tar.gz
*.rar
*.7z

# Documentation builds
docs/_build
"""
        with open(self.ignore_file, 'w', encoding='utf-8') as f:
            f.write(default_content)

    def _load_include_patterns(self) -> List[str]:
        """Load include patterns from include file."""
        patterns = []

        if self.include_file.exists():
            with open(self.include_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        patterns.append(line)
        else:
            # Create default include file
            self._create_default_include_file()

        return patterns

    def _create_default_include_file(self):
        """Create a default include file with examples."""
        default_content = """# LLM Include Files
# This file contains patterns for files to always include in LLM input
# even if they might be ignored by other rules.
# One pattern per line (relative to project root).
# Lines starting with # are comments.
# Supports glob patterns like *, ?, [abc], etc.

# Example patterns to include:
# README.md
# requirements.txt
# package.json
# Dockerfile
# .env.example
# *.md
# docs/*.rst
# config/*.yaml
# src/**/*.py
"""
        with open(self.include_file, 'w', encoding='utf-8') as f:
            f.write(default_content)

    def _should_ignore(self, path: Path) -> bool:
        """Check if a path should be ignored based on patterns."""
        try:
            relative_path = path.relative_to(self.project_path)
        except ValueError:
            # Path is not relative to project path
            return True

        # Convert to forward slashes for consistent pattern matching
        path_str = str(relative_path).replace('\\', '/')

        for pattern in self.ignore_patterns:
            # Normalize pattern to use forward slashes
            pattern_normalized = pattern.replace('\\', '/')

            # Debug print (remove this after testing)
            # if 'obj' in pattern_normalized.lower() or 'obj' in path_str.lower():
            #     print(f"Testing pattern '{pattern_normalized}' against '{path_str}'")

            # Check full path match
            if fnmatch.fnmatch(path_str, pattern_normalized):
                return True

            # Check filename only match
            if fnmatch.fnmatch(path.name, pattern_normalized):
                return True

            # Check if path starts with pattern (for directory patterns)
            if pattern_normalized.endswith('/*') or pattern_normalized.endswith('*'):
                if pattern_normalized.endswith('/*'):
                    dir_pattern = pattern_normalized[:-2]  # Remove /*
                    if path_str.startswith(dir_pattern + '/') or path_str == dir_pattern:
                        return True
                else:
                    # Pattern ends with just *, check prefix match
                    base_pattern = pattern_normalized[:-1]  # Remove *
                    if path_str.startswith(base_pattern):
                        return True

            # Check if any parent directory matches the pattern
            for parent in relative_path.parents:
                parent_str = str(parent).replace('\\', '/')
                if fnmatch.fnmatch(parent_str, pattern_normalized):
                    return True

        return False

    def _matches_include_pattern(self, path: Path) -> bool:
        """Check if a path matches any include pattern."""
        try:
            relative_path = path.relative_to(self.project_path)
        except ValueError:
            return False

        path_str = str(relative_path)

        for pattern in self.include_patterns:
            if fnmatch.fnmatch(path_str, pattern) or fnmatch.fnmatch(path.name, pattern):
                return True

        return False

    def _expand_include_patterns(self) -> Set[Path]:
        """Expand include patterns to actual file paths."""
        included_files = set()

        for pattern in self.include_patterns:
            # Use glob to find matching files
            pattern_path = self.project_path / pattern

            # Handle different glob patterns
            try:
                # First try direct glob from project root
                matches = list(self.project_path.glob(pattern))
                for match in matches:
                    if match.is_file():
                        included_files.add(match)

                # Also try recursive glob for ** patterns
                if '**' in pattern:
                    matches = list(self.project_path.rglob(pattern.replace('**/', '')))
                    for match in matches:
                        if match.is_file():
                            included_files.add(match)

            except Exception as e:
                # If glob fails, try as literal file path
                literal_path = self.project_path / pattern
                if literal_path.exists() and literal_path.is_file():
                    included_files.add(literal_path)

        return included_files

    def _is_text_file(self, file_path: Path) -> bool:
        """Check if a file is likely a text file."""
        text_extensions = {
            '.py', '.js', '.html', '.css', '.json', '.xml', '.yml', '.yaml',
            '.md', '.txt', '.rst', '.cfg', '.ini', '.conf', '.sh', '.bat',
            '.sql', '.csv', '.tsv', '.log', '.gitignore', '.dockerignore',
            '.env', '.example', '.sample', '.template', '.jsx', '.ts', '.tsx',
            '.vue', '.php', '.rb', '.go', '.rs', '.c', '.cpp', '.h', '.hpp',
            '.java', '.kt', '.swift', '.scala', '.clj', '.hs', '.elm', '.dart',
            '.r', '.R', '.m', '.pl', '.ps1', '.psm1', '.psd1', '.dockerfile',
            '.toml', '.lock', '.makefile', '.cmake', '.gradle', '.properties'
        }

        # Check extension
        if file_path.suffix.lower() in text_extensions:
            return True

        # Special case for common files without extensions
        special_files = {
            'Dockerfile', 'Makefile', 'Rakefile', 'Gemfile', 'Procfile',
            'LICENSE', 'CHANGELOG', 'AUTHORS', 'CONTRIBUTORS', 'INSTALL'
        }

        if file_path.name in special_files:
            return True

        # Check if file has no extension (might be a config file)
        if not file_path.suffix:
            try:
                with open(file_path, 'rb') as f:
                    chunk = f.read(1024)
                    return b'\x00' not in chunk  # Simple binary check
            except:
                return False

        return False

    def _get_file_content(self, file_path: Path) -> str:
        """Get content of a file safely."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            try:
                with open(file_path, 'r', encoding='latin-1') as f:
                    return f.read()
            except:
                return f"[Error: Could not read file {file_path}]"
        except Exception as e:
            return f"[Error reading file {file_path}: {str(e)}]"

    def generate_project_tree(self) -> str:
        """Generate a tree structure of the project."""
        tree_lines = [f"Project Structure: {self.project_path.name}"]
        tree_lines.append("=" * 50)

        def add_tree_items(path: Path, prefix: str = "", is_last: bool = True):
            if self._should_ignore(path):
                return

            items = []
            if path.is_dir():
                try:
                    items = sorted([p for p in path.iterdir() if not self._should_ignore(p)])
                except PermissionError:
                    return

            current_prefix = "└── " if is_last else "├── "
            tree_lines.append(f"{prefix}{current_prefix}{path.name}")

            if path.is_dir() and items:
                extension = "    " if is_last else "│   "
                for i, item in enumerate(items):
                    is_last_item = i == len(items) - 1
                    add_tree_items(item, prefix + extension, is_last_item)

        try:
            items = sorted([p for p in self.project_path.iterdir() if not self._should_ignore(p)])
            for i, item in enumerate(items):
                is_last_item = i == len(items) - 1
                add_tree_items(item, "", is_last_item)
        except PermissionError:
            tree_lines.append("Permission denied to read directory")

        return "\n".join(tree_lines)

    def collect_files(self) -> List[Path]:
        """Collect all files that should be included in the output."""
        files = set()

        # First, add files from include patterns (these override ignore patterns)
        included_files = self._expand_include_patterns()
        for file_path in included_files:
            # Include files can override ignore patterns, but still apply ignore to them
            # if they are specifically ignored (this allows for fine-grained control)
            if not self._should_ignore(file_path):
                files.add(file_path)
            else:
                # Check if the file matches include patterns more specifically than ignore
                if self._matches_include_pattern(file_path):
                    files.add(file_path)

        # Then, walk through the project and add text files that aren't ignored
        for root, dirs, filenames in os.walk(self.project_path):
            root_path = Path(root)

            # Filter directories to skip ignored ones
            dirs[:] = [d for d in dirs if not self._should_ignore(root_path / d)]

            for filename in filenames:
                file_path = root_path / filename

                # Skip if should be ignored and not specifically included
                if self._should_ignore(file_path) and not self._matches_include_pattern(file_path):
                    continue

                # Include if it's a text file or matches include pattern
                if self._is_text_file(file_path) or self._matches_include_pattern(file_path):
                    files.add(file_path)

        return sorted(files)

    def generate_llm_input(self) -> str:
        """Generate the complete LLM input."""
        output_lines = []

        # Add header
        output_lines.append("# Project Analysis for LLM")
        output_lines.append(f"Project: {self.project_path.name}")
        output_lines.append(f"Generated from: {self.project_path}")
        output_lines.append("=" * 80)
        output_lines.append("")

        # Add project tree
        output_lines.append(self.generate_project_tree())
        output_lines.append("")
        output_lines.append("=" * 80)
        output_lines.append("")

        # Add file contents
        files = self.collect_files()
        output_lines.append(f"# File Contents ({len(files)} files)")
        output_lines.append("")

        for file_path in files:
            try:
                relative_path = file_path.relative_to(self.project_path)
                output_lines.append(f"## File: {relative_path}")
                output_lines.append(f"```{file_path.suffix[1:] if file_path.suffix else 'text'}")
                output_lines.append(self._get_file_content(file_path))
                output_lines.append("```")
                output_lines.append("")
            except ValueError:
                continue

        # Write to output file
        output_content = "\n".join(output_lines)

        with open(self.output_file, 'w', encoding='utf-8') as f:
            f.write(output_content)

        return output_content

    def get_status(self) -> dict:
        """Get status information about the LLM generator."""
        included_files = self._expand_include_patterns()
        return {
            'project_path': str(self.project_path),
            'llm_folder': str(self.llm_folder),
            'ignore_file': str(self.ignore_file),
            'include_file': str(self.include_file),
            'output_file': str(self.output_file),
            'ignore_file_exists': self.ignore_file.exists(),
            'include_file_exists': self.include_file.exists(),
            'ignore_patterns_count': len(self.ignore_patterns),
            'include_patterns_count': len(self.include_patterns),
            'included_files_count': len(included_files),
        }


def main():
    parser = argparse.ArgumentParser(
        description='Generate LLM input from project structure',
        epilog='All LLM-related files (ignore.txt, include.txt, output.txt) are stored in the "llm" folder.'
    )
    parser.add_argument('project', nargs='?', default='.', help='Project directory path (default: current directory)')
    parser.add_argument('--llm-folder', default='llm', help='LLM folder name (default: llm)')
    parser.add_argument('--print', action='store_true', help='Print output to console instead of saving to file')
    parser.add_argument('--status', action='store_true', help='Show status information about LLM configuration')

    args = parser.parse_args()

    generator = LLMInputGenerator(
        project_path=args.project,
        llm_folder=args.llm_folder
    )

    if args.status:
        status = generator.get_status()
        print("LLM Generator Status:")
        print("-" * 30)
        for key, value in status.items():
            print(f"{key}: {value}")

        print("\nInclude patterns:")
        for pattern in generator.include_patterns:
            print(f"  {pattern}")

        print(f"\nExpanded include files:")
        included_files = generator._expand_include_patterns()
        for file_path in sorted(included_files):
            try:
                rel_path = file_path.relative_to(generator.project_path)
                print(f"  {rel_path}")
            except ValueError:
                print(f"  {file_path}")

        files = generator.collect_files()
        print(f"\nFinal included files ({len(files)}):")
        for file_path in files:
            try:
                rel_path = file_path.relative_to(generator.project_path)
                print(f"  {rel_path}")
            except ValueError:
                print(f"  {file_path}")

        return

    output = generator.generate_llm_input()
    files_count = len(generator.collect_files())

    if args.print:
        print(output)
    else:
        print(f"LLM input generated successfully!")
        print(f"Project: {generator.project_path}")
        print(f"Output file: {generator.output_file}")
        print(f"Files processed: {files_count}")
        print(f"LLM folder: {generator.llm_folder}")
        print(f"Character count: {len(output)}")
        print()
        print("Configuration files:")
        print(f"  - Ignore patterns: {generator.ignore_file}")
        print(f"  - Include patterns: {generator.include_file}")
        print()
        print("You can edit the ignore.txt and include.txt files to customize")
        print("which files are processed for LLM input.")
        print("Include file supports glob patterns like *, ?, **, etc.")


if __name__ == "__main__":
    main()
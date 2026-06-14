"""
PROMETHEUS — Code Parser (RAG Layer)

Uses tree-sitter to parse Python files into function-level and class-level chunks.
Each chunk carries metadata: filename, symbol name, line numbers, and type.

This is the first half of the RAG pipeline. The chunks produced here get
embedded and stored in ChromaDB by code_indexer.py.
"""
from pathlib import Path
from dataclasses import dataclass, asdict

import tree_sitter_python as tspython
from tree_sitter import Language, Parser


# Build the Python language object once at module load
PY_LANGUAGE = Language(tspython.language())


@dataclass
class CodeChunk:
    """A single parsed code unit (function, method, or class)."""
    chunk_id: str          # unique id, e.g. "src/flask/app.py::Flask.route"
    filename: str          # relative path
    symbol_name: str       # function/class/method name
    symbol_type: str       # "function" | "method" | "class"
    code: str              # the actual source code
    start_line: int
    end_line: int

    def to_dict(self):
        return asdict(self)


class CodeParser:
    """Parses Python source into structured, embeddable chunks."""

    # tree-sitter node types we care about
    FUNCTION_NODE = "function_definition"
    CLASS_NODE = "class_definition"

    def __init__(self):
        self.parser = Parser(PY_LANGUAGE)

    # ----------------------------------------------------------------
    # Public API
    # ----------------------------------------------------------------
    def parse_file(self, filepath: Path, repo_root: Path) -> list[CodeChunk]:
        """Parse a single .py file into a list of CodeChunks."""
        try:
            source_bytes = filepath.read_bytes()
        except Exception:
            return []

        source = source_bytes.decode("utf-8", errors="ignore")
        tree = self.parser.parse(source_bytes)
        rel_path = str(filepath.relative_to(repo_root)).replace("\\", "/")

        chunks = []
        self._walk(tree.root_node, source, rel_path, chunks, parent_class=None)
        return chunks

    def parse_directory(self, repo_root: Path,
                        ignore_dirs=("tests", "test", "__pycache__",
                                     ".git", "docs", "examples")) -> list[CodeChunk]:
        """Parse every .py file in a repo into chunks."""
        repo_root = Path(repo_root)
        all_chunks = []
        py_files = [
            f for f in repo_root.rglob("*.py")
            if not any(part in ignore_dirs for part in f.parts)
        ]
        for f in py_files:
            all_chunks.extend(self.parse_file(f, repo_root))
        return all_chunks

    # ----------------------------------------------------------------
    # Internal: walk the syntax tree
    # ----------------------------------------------------------------
    def _node_text(self, node, source: str) -> str:
        return source[node.start_byte:node.end_byte]

    def _get_name(self, node, source: str) -> str:
        """Extract the name identifier from a function/class node."""
        for child in node.children:
            if child.type == "identifier":
                return self._node_text(child, source)
        return "<anonymous>"

    def _walk(self, node, source, rel_path, chunks, parent_class):
        """Recursively walk the AST collecting functions and classes."""
        for child in node.children:
            if child.type == self.CLASS_NODE:
                class_name = self._get_name(child, source)
                # Add the class itself as a chunk (its signature + docstring area)
                chunks.append(self._make_chunk(
                    child, source, rel_path,
                    symbol_name=class_name,
                    symbol_type="class",
                ))
                # Recurse into the class body to grab methods
                self._walk(child, source, rel_path, chunks, parent_class=class_name)

            elif child.type == self.FUNCTION_NODE:
                fn_name = self._get_name(child, source)
                if parent_class:
                    symbol_name = f"{parent_class}.{fn_name}"
                    symbol_type = "method"
                else:
                    symbol_name = fn_name
                    symbol_type = "function"
                chunks.append(self._make_chunk(
                    child, source, rel_path,
                    symbol_name=symbol_name,
                    symbol_type=symbol_type,
                ))
            else:
                # Keep walking for nested definitions
                self._walk(child, source, rel_path, chunks, parent_class)

    def _make_chunk(self, node, source, rel_path, symbol_name, symbol_type):
        start_line = node.start_point[0] + 1   # tree-sitter is 0-indexed
        end_line = node.end_point[0] + 1
        code = self._node_text(node, source)
        # For classes, only keep the first ~30 lines (signature + docstring + attrs)
        # so the chunk isn't the entire class body (methods are separate chunks)
        if symbol_type == "class":
            lines = code.splitlines()
            if len(lines) > 30:
                code = "\n".join(lines[:30]) + "\n    # ... (methods indexed separately)"
        return CodeChunk(
            chunk_id=f"{rel_path}::{symbol_name}",
            filename=rel_path,
            symbol_name=symbol_name,
            symbol_type=symbol_type,
            code=code,
            start_line=start_line,
            end_line=end_line,
        )


# Quick self-test when run directly
if __name__ == "__main__":
    import sys
    repo = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/demo_repo/flask")
    parser = CodeParser()
    chunks = parser.parse_directory(repo)
    print(f"Parsed {len(chunks)} chunks from {repo}")
    print("\nSample chunks:")
    for c in chunks[:8]:
        print(f"  [{c.symbol_type:8}] {c.symbol_name:30} "
              f"{c.filename}:{c.start_line}-{c.end_line}")

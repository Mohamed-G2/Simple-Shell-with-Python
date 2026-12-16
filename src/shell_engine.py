"""
Simple Shell Engine — Operating Systems Project
================================================
A clean, modular, cross-platform Command-Line Interpreter implemented using
only the Python 3 standard library.

The interpreter is divided into 4 explicit, traceable Operating Systems stages:
  1. Stage 1 — Tokenizer / Lexer : tokenize(raw_cmd) -> list[Token]
  2. Stage 2 — Parser            : parse(tokens)     -> list[CommandNode]
  3. Stage 3 — Executor          : execute(pipeline) -> (stdout, stage_traces)
  4. Stage 4 — Execution Logger  : ExecutionRecord   -> structured audit trail
"""

from __future__ import annotations

import csv
import io
import json
import os
import shutil
import stat
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


# =============================================================================
# Exceptions
# =============================================================================

class ShellSyntaxError(Exception):
    """Raised when Lexing (Stage 1) or Parsing (Stage 2) detects invalid syntax."""

    def __init__(self, stage: str, message: str) -> None:
        super().__init__(message)
        self.stage = stage  # "LEXER" or "PARSER"
        self.message = message


class ShellExecutionError(Exception):
    """Raised when a command fails during Stage 3 (Execution)."""

    def __init__(self, message: str, stage_index: int = 0) -> None:
        super().__init__(message)
        self.message = message
        self.stage_index = stage_index


# =============================================================================
# Data Models (Structured Outputs of Each OS Stage)
# =============================================================================

@dataclass
class Token:
    """Represents a single lexical unit produced by Stage 1 (Tokenizer/Lexer)."""

    type: str   # COMMAND | ARG | PIPE | REDIRECT_OUT | REDIRECT_APPEND | REDIRECT_IN
    value: str
    position: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CommandNode:
    """
    Represents a single command stage inside a pipeline (produced by Stage 2).

    Example: `grep Ahmed > result.txt` becomes:
      CommandNode(command="grep", args=["Ahmed"], output_file="result.txt", append_mode=False)
    """

    command: str
    args: List[str] = field(default_factory=list)
    input_file: Optional[str] = None
    output_file: Optional[str] = None
    append_mode: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ExecutionRecord:
    """Structured audit log entry captured for every executed command."""

    id: int
    timestamp: str
    cwd: str
    raw_input: str
    tokens: List[Dict[str, Any]]
    parsed_stages: List[Dict[str, Any]]
    stdout: str
    stderr: str
    status: str  # "SUCCESS" or "ERROR"
    duration_ms: float
    error_stage: Optional[str] = None      # "LEXER" | "PARSER" | "EXECUTOR" | None
    stage_traces: List[Dict[str, Any]] = field(default_factory=list)
    has_pipe: bool = False
    has_redirection: bool = False
    clear_screen: bool = False
    exit_requested: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# =============================================================================
# Stage 1 — Tokenizer / Lexer
# =============================================================================

OPERATOR_TOKENS = {
    "|": "PIPE",
    ">>": "REDIRECT_APPEND",
    ">": "REDIRECT_OUT",
    "<": "REDIRECT_IN",
}


def tokenize(raw_cmd: str) -> List[Token]:
    """
    Stage 1 (Lexer): Convert a raw command string into a list of typed Tokens.

    Handles:
      - Whitespace splitting
      - Single-quoted ('...') and double-quoted ("...") strings
      - Escape sequences inside double quotes (e.g., \\")
      - Shell operators: |, >, >>, < (with or without surrounding spaces)
      - Labeling each word as COMMAND or ARG based on grammatical position
    """
    raw_tokens: List[Tuple[str, str, int]] = []  # (raw_kind, value, start_pos)
    n = len(raw_cmd)
    i = 0

    while i < n:
        ch = raw_cmd[i]

        # 1. Skip whitespace
        if ch.isspace():
            i += 1
            continue

        # 2. Check two-character operator first: '>>'
        if raw_cmd[i : i + 2] == ">>":
            raw_tokens.append(("OP", ">>", i))
            i += 2
            continue

        # 3. Check single-character operators: '|', '>', '<'
        if ch in ("|", ">", "<"):
            raw_tokens.append(("OP", ch, i))
            i += 1
            continue

        # 4. Scan a word (may include quoted substrings)
        start_pos = i
        buffer: List[str] = []

        while i < n:
            c = raw_cmd[i]

            if c.isspace() or c in ("|", ">", "<"):
                break

            if c in ("'", '"'):
                quote_char = c
                i += 1  # consume opening quote
                closed = False

                while i < n:
                    qc = raw_cmd[i]
                    if qc == "\\" and quote_char == '"' and i + 1 < n and raw_cmd[i + 1] in ('"', "\\"):
                        buffer.append(raw_cmd[i + 1])
                        i += 2
                        continue
                    if qc == quote_char:
                        closed = True
                        i += 1  # consume closing quote
                        break
                    buffer.append(qc)
                    i += 1

                if not closed:
                    raise ShellSyntaxError(
                        "LEXER",
                        f"Syntax error: unclosed {quote_char} quote starting at position {start_pos}",
                    )
            else:
                buffer.append(c)
                i += 1

        raw_tokens.append(("WORD", "".join(buffer), start_pos))

    # 5. Assign semantic token types (COMMAND, ARG, PIPE, REDIRECT_*)
    tokens: List[Token] = []
    expect_command = True
    expect_redirect_target = False

    for kind, value, pos in raw_tokens:
        if kind == "OP":
            tok_type = OPERATOR_TOKENS[value]
            tokens.append(Token(type=tok_type, value=value, position=pos))

            if tok_type == "PIPE":
                expect_command = True
                expect_redirect_target = False
            else:
                # After >, >>, or < the next word is a filename argument
                expect_redirect_target = True
        else:
            if expect_redirect_target:
                tokens.append(Token(type="ARG", value=value, position=pos))
                expect_redirect_target = False
            elif expect_command:
                tokens.append(Token(type="COMMAND", value=value, position=pos))
                expect_command = False
            else:
                tokens.append(Token(type="ARG", value=value, position=pos))

    return tokens


# =============================================================================
# Stage 2 — Parser
# =============================================================================

REDIRECT_TYPES = {"REDIRECT_IN", "REDIRECT_OUT", "REDIRECT_APPEND"}


def parse(tokens: List[Token]) -> List[CommandNode]:
    """
    Stage 2 (Parser): Transform a flat list of Tokens into a pipeline of CommandNodes.

    Validates common shell syntax errors clearly:
      - Leading pipe: `| ls`
      - Trailing pipe: `ls |`
      - Empty stage between pipes: `ls | | wc`
      - Missing filename after redirection: `echo hi >`
      - Missing command name: `> out.txt`
    """
    if not tokens:
        return []

    # Check leading pipe immediately
    if tokens[0].type == "PIPE":
        raise ShellSyntaxError("PARSER", "Syntax error: unexpected pipe '|' at start of command")

    pipeline: List[CommandNode] = []
    idx = 0
    total = len(tokens)

    while idx < total:
        command: Optional[str] = None
        args: List[str] = []
        input_file: Optional[str] = None
        output_file: Optional[str] = None
        append_mode = False

        # Consume tokens belonging to one pipeline stage (until PIPE or end)
        while idx < total and tokens[idx].type != "PIPE":
            tok = tokens[idx]

            if tok.type in REDIRECT_TYPES:
                # Must be followed by a filename token (ARG/COMMAND, not another operator)
                if idx + 1 >= total or tokens[idx + 1].type in REDIRECT_TYPES or tokens[idx + 1].type == "PIPE":
                    raise ShellSyntaxError(
                        "PARSER",
                        f"Syntax error: missing filename after redirection operator '{tok.value}'",
                    )

                filename = tokens[idx + 1].value
                if not filename.strip():
                    raise ShellSyntaxError(
                        "PARSER",
                        f"Syntax error: empty filename after redirection operator '{tok.value}'",
                    )

                if tok.type == "REDIRECT_IN":
                    input_file = filename
                elif tok.type == "REDIRECT_OUT":
                    output_file = filename
                    append_mode = False
                elif tok.type == "REDIRECT_APPEND":
                    output_file = filename
                    append_mode = True

                idx += 2
                continue

            if command is None:
                command = tok.value
            else:
                args.append(tok.value)
            idx += 1

        # Every stage must contain an actual command
        if command is None:
            raise ShellSyntaxError("PARSER", "Syntax error: missing command before operator")

        pipeline.append(
            CommandNode(
                command=command,
                args=args,
                input_file=input_file,
                output_file=output_file,
                append_mode=append_mode,
            )
        )

        # If stopped on a PIPE, consume it and ensure another stage follows
        if idx < total and tokens[idx].type == "PIPE":
            idx += 1
            if idx >= total:
                raise ShellSyntaxError("PARSER", "Syntax error: expected command after pipe '|'")
            if tokens[idx].type == "PIPE":
                raise ShellSyntaxError("PARSER", "Syntax error: empty command between pipes '|'")

    return pipeline


# =============================================================================
# Sample Workspace Seed Data
# =============================================================================

DEFAULT_SAMPLE_FILES: Dict[str, str] = {
    "welcome.txt": (
        "=================================================\n"
        "  Welcome to Simple Shell (OS Course Project)\n"
        "=================================================\n"
        "This sandbox workspace is safe for live OS demos.\n"
        "Try running commands like:\n"
        "  ls -la\n"
        "  cat students.txt | grep Ali | wc\n"
        "  echo \"Hello OS!\" > greeting.txt\n"
        "  cat greeting.txt\n"
    ),
    "students.txt": (
        "ID   | Name            | Track             | Grade\n"
        "-----+-----------------+-------------------+------\n"
        "101  | Ahmed Hassan    | Operating Systems | A\n"
        "102  | Ali Mahmoud     | Operating Systems | A-\n"
        "103  | Sara Ibrahim    | Computer Networks | A\n"
        "104  | Ali Mansour     | Systems Security  | B+\n"
        "105  | Omar Khaled     | Operating Systems | B\n"
        "106  | Ahmed Tarek     | Distributed Sys   | A\n"
        "107  | Mona Adel       | Compilers         | A-\n"
        "108  | Ali Youssef     | Operating Systems | A\n"
        "109  | Nour El-Din     | Database Internals| B+\n"
        "110  | Ahmed Samir     | Operating Systems | A-\n"
    ),
    "logs.txt": (
        "[2026-12-16 09:00:01] INFO  kernel: Simple Shell initialized\n"
        "[2026-12-16 09:00:04] INFO  vfs: Mounted sandbox_workspace\n"
        "[2026-12-16 09:01:12] WARN  parser: Empty input received\n"
        "[2026-12-16 09:02:30] INFO  exec: Command 'ls -la' completed in 0.42ms\n"
        "[2026-12-16 09:03:45] ERROR exec: File 'missing.txt' not found\n"
        "[2026-12-16 09:04:10] INFO  pipe: Connected stdout(stage 1) -> stdin(stage 2)\n"
        "[2026-12-16 09:05:22] WARN  fs: Attempted access outside sandbox blocked\n"
        "[2026-12-16 09:06:05] ERROR parser: Missing filename after '>' operator\n"
        "[2026-12-16 09:07:19] INFO  exec: Pipeline completed with status SUCCESS\n"
    ),
}


# =============================================================================
# Stage 3 & Stage 4 — Executor + Session State & Logging Engine
# =============================================================================

class ShellEngine:
    """
    Stateful Simple Shell Interpreter.

    Manages:
      - Sandboxed filesystem directory (`sandbox_workspace/`)
      - Current working directory (`cwd`)
      - Built-in command dispatch table
      - Pipeline execution with I/O redirection (`<`, `>`, `>>`, `|`)
      - Structured execution history and analytics (`logs`)
    """

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        if workspace_root is None:
            project_root = Path(__file__).resolve().parent.parent
            workspace_root = project_root / "sandbox_workspace"

        self.root_dir: Path = Path(workspace_root).resolve()
        self.cwd: Path = self.root_dir
        self.logs: List[ExecutionRecord] = []
        self._next_id: int = 1
        self._clear_flag: bool = False
        self._exit_flag: bool = False

        # Ensure sandbox workspace exists and contains starter demo files
        self.ensure_workspace()

        # Dispatch table mapping command names to Python handler methods
        self.commands: Dict[str, Callable[[List[str], str], str]] = {
            "ls": self._cmd_ls,
            "cd": self._cmd_cd,
            "mkdir": self._cmd_mkdir,
            "cat": self._cmd_cat,
            "pwd": self._cmd_pwd,
            "echo": self._cmd_echo,
            "touch": self._cmd_touch,
            "rm": self._cmd_rm,
            "grep": self._cmd_grep,
            "wc": self._cmd_wc,
            "history": self._cmd_history,
            "help": self._cmd_help,
            "clear": self._cmd_clear,
            "exit": self._cmd_exit,
        }

    # -------------------------------------------------------------------------
    # Sandbox Workspace Management
    # -------------------------------------------------------------------------

    def ensure_workspace(self) -> None:
        """Create sandbox_workspace/ and populate default sample files if missing."""
        self.root_dir.mkdir(parents=True, exist_ok=True)
        for filename, content in DEFAULT_SAMPLE_FILES.items():
            filepath = self.root_dir / filename
            if not filepath.exists():
                filepath.write_text(content, encoding="utf-8")

    def reset_workspace(self) -> None:
        """Reset sandbox_workspace/ back to its clean initial 3-file state."""
        if self.root_dir.exists():
            for child in self.root_dir.iterdir():
                if child.is_dir():
                    shutil.rmtree(child)
                else:
                    child.unlink()
        self.cwd = self.root_dir
        self.ensure_workspace()

    def get_virtual_cwd(self) -> str:
        """Return a clean Unix-style path relative to sandbox root (e.g., ~/sandbox/docs)."""
        rel = self.cwd.relative_to(self.root_dir)
        if str(rel) == ".":
            return "~/sandbox"
        return "~/sandbox/" + rel.as_posix()

    def get_prompt(self) -> str:
        """Return the classic CLI shell prompt."""
        return f"mini-shell:{self.get_virtual_cwd()}$ "

    def _resolve_path(self, raw_path: str) -> Path:
        """
        Resolve a user-supplied path safely inside sandbox_workspace/.

        Supports '~', '.', '..', relative paths, and forward/backslashes.
        Blocks any path that attempts to escape outside sandbox_workspace/.
        """
        cleaned = raw_path.strip()
        if not cleaned or cleaned == "~":
            return self.root_dir

        if cleaned.startswith("~/sandbox"):
            remainder = cleaned[len("~/sandbox"):].lstrip("/\\")
            candidate = (self.root_dir / remainder).resolve()
        elif cleaned.startswith("~/") or cleaned.startswith("~\\"):
            remainder = cleaned[2:]
            candidate = (self.root_dir / remainder).resolve()
        else:
            path_obj = Path(cleaned)
            if path_obj.is_absolute():
                # Map leading "/" to sandbox root rather than host C:\
                if cleaned.startswith("/") or cleaned.startswith("\\"):
                    candidate = (self.root_dir / cleaned.lstrip("/\\")).resolve()
                else:
                    candidate = path_obj.resolve()
            else:
                candidate = (self.cwd / path_obj).resolve()

        # Security boundary check: candidate must stay inside self.root_dir
        try:
            candidate.relative_to(self.root_dir)
        except ValueError:
            raise ShellExecutionError(
                f"Permission denied: '{raw_path}' escapes sandbox workspace"
            )

        return candidate

    # -------------------------------------------------------------------------
    # Top-Level Run Entry Point (Orchestrates All 4 OS Stages)
    # -------------------------------------------------------------------------

    def run_command(self, raw_cmd: str) -> ExecutionRecord:
        """
        Run a complete shell cycle:
          1. Tokenize (Lexer)
          2. Parse (Pipeline AST)
          3. Execute (Stream redirection & Piping)
          4. Record ExecutionRecord in history logs
        """
        start_time = time.perf_counter()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cwd_before = self.get_virtual_cwd()

        self._clear_flag = False
        self._exit_flag = False

        tokens: List[Token] = []
        pipeline: List[CommandNode] = []
        stage_traces: List[Dict[str, Any]] = []
        stdout = ""
        stderr = ""
        status = "SUCCESS"
        error_stage: Optional[str] = None

        stripped = raw_cmd.strip()

        if stripped:
            try:
                # Stage 1: Tokenize / Lex
                tokens = tokenize(stripped)

                # Stage 2: Parse into CommandNode pipeline
                pipeline = parse(tokens)

                # Stage 3: Execute pipeline with I/O redirection and piping
                stdout, stage_traces = self.execute(pipeline)

            except ShellSyntaxError as exc:
                status = "ERROR"
                stderr = exc.message
                error_stage = exc.stage
            except ShellExecutionError as exc:
                status = "ERROR"
                stderr = exc.message
                error_stage = "EXECUTOR"
            except Exception as exc:
                status = "ERROR"
                stderr = f"Unexpected shell error: {exc}"
                error_stage = "EXECUTOR"

        duration_ms = round((time.perf_counter() - start_time) * 1000, 3)

        has_pipe = len(pipeline) > 1 or any(t.type == "PIPE" for t in tokens)
        has_redirection = any(
            t.type in REDIRECT_TYPES for t in tokens
        )

        record = ExecutionRecord(
            id=self._next_id,
            timestamp=timestamp,
            cwd=self.get_virtual_cwd() if status == "SUCCESS" else cwd_before,
            raw_input=raw_cmd,
            tokens=[t.to_dict() for t in tokens],
            parsed_stages=[node.to_dict() for node in pipeline],
            stdout=stdout,
            stderr=stderr,
            status=status,
            duration_ms=duration_ms,
            error_stage=error_stage,
            stage_traces=stage_traces,
            has_pipe=has_pipe,
            has_redirection=has_redirection,
            clear_screen=self._clear_flag,
            exit_requested=self._exit_flag,
        )

        # Only store non-empty commands in the audit log
        if stripped:
            self._next_id += 1
            self.logs.append(record)

        return record

    # -------------------------------------------------------------------------
    # Stage 3 — Pipeline Executor (Pipes + I/O Redirection)
    # -------------------------------------------------------------------------

    def execute(self, pipeline: List[CommandNode]) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Stage 3 (Executor): Execute a list of CommandNode stages sequentially,
        wiring stdout of stage N into stdin of stage N+1 for pipes (`|`), and
        applying file redirection (`<`, `>`, `>>`) per stage.
        """
        if not pipeline:
            return "", []

        current_pipe_buffer = ""
        final_stdout = ""
        stage_traces: List[Dict[str, Any]] = []
        total_stages = len(pipeline)

        for idx, node in enumerate(pipeline):
            is_last_stage = idx == total_stages - 1

            # --- A. Prepare stdin stream for this stage ---
            if node.input_file is not None:
                in_path = self._resolve_path(node.input_file)
                if not in_path.exists():
                    raise ShellExecutionError(
                        f"Redirection error: input file '{node.input_file}' not found",
                        stage_index=idx,
                    )
                if in_path.is_dir():
                    raise ShellExecutionError(
                        f"Redirection error: '{node.input_file}' is a directory",
                        stage_index=idx,
                    )
                try:
                    stage_stdin = in_path.read_text(encoding="utf-8")
                except OSError as exc:
                    raise ShellExecutionError(
                        f"Redirection error: cannot read '{node.input_file}': {exc}",
                        stage_index=idx,
                    )
                stdin_source = f"file:{node.input_file}"
            elif idx > 0:
                stage_stdin = current_pipe_buffer
                stdin_source = f"pipe:stage_{idx}"
            else:
                stage_stdin = ""
                stdin_source = "none"

            # --- B. Lookup and run command handler ---
            handler = self.commands.get(node.command)
            if handler is None:
                raise ShellExecutionError(
                    f"Command not found: '{node.command}'. Type 'help' to see available commands.",
                    stage_index=idx,
                )

            stage_stdout = handler(node.args, stage_stdin)

            # --- C. Route stdout stream (file redirection, pipe, or terminal) ---
            if node.output_file is not None:
                out_path = self._resolve_path(node.output_file)
                if out_path.exists() and out_path.is_dir():
                    raise ShellExecutionError(
                        f"Redirection error: '{node.output_file}' is a directory",
                        stage_index=idx,
                    )
                if not out_path.parent.exists():
                    raise ShellExecutionError(
                        f"Redirection error: directory '{out_path.parent.name}' does not exist",
                        stage_index=idx,
                    )
                mode = "a" if node.append_mode else "w"
                try:
                    with out_path.open(mode, encoding="utf-8") as fh:
                        fh.write(stage_stdout)
                except OSError as exc:
                    raise ShellExecutionError(
                        f"Redirection error: cannot write '{node.output_file}': {exc}",
                        stage_index=idx,
                    )

                stdout_target = (
                    f"file:{node.output_file} (append)"
                    if node.append_mode
                    else f"file:{node.output_file} (overwrite)"
                )
                # Writing to a file consumes stdout so nothing flows onward
                current_pipe_buffer = ""
                if is_last_stage:
                    final_stdout = ""
            elif not is_last_stage:
                stdout_target = f"pipe:stage_{idx + 2}"
                current_pipe_buffer = stage_stdout
            else:
                stdout_target = "terminal"
                final_stdout = stage_stdout

            stage_traces.append(
                {
                    "stage_index": idx + 1,
                    "command": node.command,
                    "args": node.args,
                    "stdin_source": stdin_source,
                    "stdout_target": stdout_target,
                    "stdin_bytes": len(stage_stdin.encode("utf-8")),
                    "stdout_bytes": len(stage_stdout.encode("utf-8")),
                    "output_preview": stage_stdout[:160],
                    "status": "SUCCESS",
                }
            )

        return final_stdout, stage_traces

    # =========================================================================
    # Built-in Commands (Implemented Safely in Pure Python)
    # =========================================================================

    def _cmd_ls(self, args: List[str], stdin_data: str) -> str:
        """List directory contents. Supports -l (long format) and -a (all/hidden)."""
        show_all = False
        long_format = False
        target_arg: Optional[str] = None

        for arg in args:
            if arg.startswith("-") and len(arg) > 1:
                for flag in arg[1:]:
                    if flag == "a":
                        show_all = True
                    elif flag == "l":
                        long_format = True
                    else:
                        raise ShellExecutionError(f"ls: invalid option '-{flag}' (supported: -l, -a)")
            else:
                if target_arg is not None:
                    raise ShellExecutionError("ls: too many path arguments")
                target_arg = arg

        target = self._resolve_path(target_arg) if target_arg else self.cwd
        if not target.exists():
            raise ShellExecutionError(
                f"ls: cannot access '{target_arg}': No such file or directory"
            )

        # Single-file listing
        if target.is_file():
            if long_format:
                return self._format_long_entry(target.name, target) + "\n"
            return target.name + "\n"

        # Directory listing
        entries: List[Tuple[str, Path]] = []
        if show_all:
            entries.append((".", target))
            parent = target.parent if target != self.root_dir else self.root_dir
            entries.append(("..", parent))

        children = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        for child in children:
            if not show_all and child.name.startswith("."):
                continue
            entries.append((child.name, child))

        if not entries:
            return ""

        if long_format:
            lines = [f"total {len(entries)}"]
            for display_name, path_obj in entries:
                lines.append(self._format_long_entry(display_name, path_obj))
            return "\n".join(lines) + "\n"

        names = [
            f"{name}/" if path_obj.is_dir() and name not in (".", "..") else name
            for name, path_obj in entries
        ]
        return "  ".join(names) + "\n"

    @staticmethod
    def _format_long_entry(display_name: str, path_obj: Path) -> str:
        """Format a single directory entry in Unix `ls -l` style."""
        info = path_obj.stat()
        is_dir = path_obj.is_dir()
        perms = "drwxr-xr-x" if is_dir else "-rw-r--r--"
        try:
            mode_str = stat.filemode(info.st_mode)
            if mode_str and len(mode_str) == 10:
                perms = mode_str
        except Exception:
            pass
        size = info.st_size
        mtime = datetime.fromtimestamp(info.st_mtime).strftime("%Y-%m-%d %H:%M")
        suffix = "/" if is_dir and display_name not in (".", "..") else ""
        return f"{perms}  {size:>8}  {mtime}  {display_name}{suffix}"

    def _cmd_cd(self, args: List[str], stdin_data: str) -> str:
        """Change the current working directory inside the sandbox."""
        if len(args) > 1:
            raise ShellExecutionError("cd: too many arguments")

        target_arg = args[0] if args else "~"
        target = self._resolve_path(target_arg)

        if not target.exists():
            raise ShellExecutionError(f"cd: '{target_arg}': No such file or directory")
        if not target.is_dir():
            raise ShellExecutionError(f"cd: '{target_arg}': Not a directory")

        self.cwd = target
        return ""

    def _cmd_mkdir(self, args: List[str], stdin_data: str) -> str:
        """Create one or more directories. Supports -p for nested directories."""
        parents = False
        dirs: List[str] = []

        for arg in args:
            if arg == "-p":
                parents = True
            elif arg.startswith("-"):
                raise ShellExecutionError(f"mkdir: invalid option '{arg}' (supported: -p)")
            else:
                dirs.append(arg)

        if not dirs:
            raise ShellExecutionError("mkdir: missing directory name (usage: mkdir [-p] <dir>)")

        for raw_dir in dirs:
            target = self._resolve_path(raw_dir)
            if target.exists():
                if parents and target.is_dir():
                    continue
                raise ShellExecutionError(f"mkdir: cannot create directory '{raw_dir}': File exists")
            if not target.parent.exists() and not parents:
                raise ShellExecutionError(
                    f"mkdir: cannot create directory '{raw_dir}': Parent directory does not exist (use -p)"
                )
            target.mkdir(parents=parents, exist_ok=parents)

        return ""

    def _cmd_cat(self, args: List[str], stdin_data: str) -> str:
        """Read and output file contents, or pass through piped/redirected stdin."""
        if not args:
            return stdin_data

        chunks: List[str] = []
        for raw_file in args:
            if raw_file == "-":
                chunks.append(stdin_data)
                continue
            target = self._resolve_path(raw_file)
            if not target.exists():
                raise ShellExecutionError(f"cat: '{raw_file}': No such file or directory")
            if target.is_dir():
                raise ShellExecutionError(f"cat: '{raw_file}': Is a directory")
            try:
                chunks.append(target.read_text(encoding="utf-8"))
            except OSError as exc:
                raise ShellExecutionError(f"cat: cannot read '{raw_file}': {exc}")

        return "".join(chunks)

    def _cmd_pwd(self, args: List[str], stdin_data: str) -> str:
        """Print current working directory."""
        return self.get_virtual_cwd() + "\n"

    def _cmd_echo(self, args: List[str], stdin_data: str) -> str:
        """Output arguments separated by spaces. Supports -n to omit trailing newline."""
        no_newline = False
        words = list(args)
        if words and words[0] == "-n":
            no_newline = True
            words = words[1:]

        text = " ".join(words)
        return text if no_newline else text + "\n"

    def _cmd_touch(self, args: List[str], stdin_data: str) -> str:
        """Create empty file(s) or update their modification timestamp."""
        if not args:
            raise ShellExecutionError("touch: missing file operand (usage: touch <file>)")

        for raw_file in args:
            target = self._resolve_path(raw_file)
            if not target.parent.exists():
                raise ShellExecutionError(
                    f"touch: cannot touch '{raw_file}': Parent directory does not exist"
                )
            if target.exists():
                os.utime(target, None)
            else:
                target.write_text("", encoding="utf-8")

        return ""

    def _cmd_rm(self, args: List[str], stdin_data: str) -> str:
        """Remove files (or directories when -r / -rf is passed)."""
        recursive = False
        force = False
        targets: List[str] = []

        for arg in args:
            if arg.startswith("-") and len(arg) > 1:
                for flag in arg[1:]:
                    if flag == "r":
                        recursive = True
                    elif flag == "f":
                        force = True
                    else:
                        raise ShellExecutionError(f"rm: invalid option '-{flag}' (supported: -r, -f)")
            else:
                targets.append(arg)

        if not targets:
            raise ShellExecutionError("rm: missing operand (usage: rm [-r] <file_or_dir>)")

        for raw_target in targets:
            target = self._resolve_path(raw_target)
            if target == self.root_dir:
                raise ShellExecutionError("rm: cannot remove sandbox root directory")
            if target == self.cwd or target in self.cwd.parents:
                raise ShellExecutionError("rm: cannot remove current working directory or its parent")

            if not target.exists():
                if force:
                    continue
                raise ShellExecutionError(f"rm: cannot remove '{raw_target}': No such file or directory")

            if target.is_dir():
                if not recursive:
                    raise ShellExecutionError(
                        f"rm: cannot remove '{raw_target}': Is a directory (use rm -r)"
                    )
                shutil.rmtree(target)
            else:
                target.unlink()

        return ""

    def _cmd_grep(self, args: List[str], stdin_data: str) -> str:
        """
        Filter lines matching a substring pattern.
        Usage: grep [-i] [-n] [-v] <pattern> [file ...]
        Reads from piped/redirected stdin if no files are specified.
        """
        ignore_case = False
        show_line_numbers = False
        invert_match = False
        positional: List[str] = []

        for arg in args:
            if arg.startswith("-") and len(arg) > 1 and not positional:
                for flag in arg[1:]:
                    if flag == "i":
                        ignore_case = True
                    elif flag == "n":
                        show_line_numbers = True
                    elif flag == "v":
                        invert_match = True
                    else:
                        raise ShellExecutionError(
                            f"grep: invalid option '-{flag}' (supported: -i, -n, -v)"
                        )
            else:
                positional.append(arg)

        if not positional:
            raise ShellExecutionError("grep: missing pattern (usage: grep [-i|-n|-v] <pattern> [file])")

        pattern = positional[0]
        files = positional[1:]
        needle = pattern.lower() if ignore_case else pattern

        sources: List[Tuple[Optional[str], str]] = []
        if files:
            for raw_file in files:
                target = self._resolve_path(raw_file)
                if not target.exists():
                    raise ShellExecutionError(f"grep: '{raw_file}': No such file or directory")
                if target.is_dir():
                    raise ShellExecutionError(f"grep: '{raw_file}': Is a directory")
                sources.append((raw_file if len(files) > 1 else None, target.read_text(encoding="utf-8")))
        else:
            sources.append((None, stdin_data))

        matched_lines: List[str] = []
        for label, content in sources:
            for line_no, line in enumerate(content.splitlines(), start=1):
                haystack = line.lower() if ignore_case else line
                is_match = needle in haystack
                if invert_match:
                    is_match = not is_match
                if is_match:
                    prefix = ""
                    if label:
                        prefix += f"{label}:"
                    if show_line_numbers:
                        prefix += f"{line_no}:"
                    matched_lines.append(f"{prefix}{line}")

        return ("\n".join(matched_lines) + "\n") if matched_lines else ""

    def _cmd_wc(self, args: List[str], stdin_data: str) -> str:
        """
        Count lines, words, and characters from file(s) or piped stdin.
        Supports -l (lines), -w (words), -c (chars).
        """
        want_l = False
        want_w = False
        want_c = False
        files: List[str] = []

        for arg in args:
            if arg.startswith("-") and len(arg) > 1:
                for flag in arg[1:]:
                    if flag == "l":
                        want_l = True
                    elif flag == "w":
                        want_w = True
                    elif flag == "c":
                        want_c = True
                    else:
                        raise ShellExecutionError(f"wc: invalid option '-{flag}' (supported: -l, -w, -c)")
            else:
                files.append(arg)

        if not (want_l or want_w or want_c):
            want_l = want_w = want_c = True

        def format_counts(text: str, label: str = "") -> str:
            line_count = len(text.splitlines())
            word_count = len(text.split())
            char_count = len(text)
            parts: List[str] = []
            if want_l:
                parts.append(f"{line_count} lines")
            if want_w:
                parts.append(f"{word_count} words")
            if want_c:
                parts.append(f"{char_count} chars")
            summary = " | ".join(parts)
            return f"{summary}  ({label})" if label else summary

        if not files:
            return format_counts(stdin_data) + "\n"

        output_lines: List[str] = []
        combined_text = ""
        for raw_file in files:
            target = self._resolve_path(raw_file)
            if not target.exists():
                raise ShellExecutionError(f"wc: '{raw_file}': No such file or directory")
            if target.is_dir():
                raise ShellExecutionError(f"wc: '{raw_file}': Is a directory")
            text = target.read_text(encoding="utf-8")
            combined_text += text
            output_lines.append(format_counts(text, raw_file))

        if len(files) > 1:
            output_lines.append(format_counts(combined_text, "total"))

        return "\n".join(output_lines) + "\n"

    def _cmd_history(self, args: List[str], stdin_data: str) -> str:
        """Display previously executed commands."""
        limit: Optional[int] = None
        if args:
            try:
                limit = int(args[0])
                if limit < 1:
                    raise ValueError
            except ValueError:
                raise ShellExecutionError("history: argument must be a positive integer")

        entries = self.logs[-limit:] if limit is not None else self.logs
        if not entries:
            return "(no command history yet)\n"

        lines = [
            f"{rec.id:>4}  [{rec.status:<7}]  {rec.raw_input}"
            for rec in entries
        ]
        return "\n".join(lines) + "\n"

    def _cmd_help(self, args: List[str], stdin_data: str) -> str:
        """Show built-in commands and I/O operator documentation."""
        return (
            "Simple Shell — Built-in Commands & Operators\n"
            "============================================\n"
            "Core Commands:\n"
            "  ls [-l] [-a] [path]     List files and directories\n"
            "  cd [dir]                Change working directory (supports .., ., ~)\n"
            "  mkdir [-p] <dir>        Create new directory\n"
            "  cat [file ...]          Print file contents (or piped stdin)\n"
            "\n"
            "Helper Commands:\n"
            "  pwd                     Print current working directory\n"
            "  echo [-n] <text...>     Print text to stdout\n"
            "  touch <file>            Create an empty file or update timestamp\n"
            "  rm [-r] [-f] <target>   Delete a file (or directory with -r)\n"
            "  grep [-i|-n|-v] <pat>   Filter matching lines from file or stdin\n"
            "  wc [-l|-w|-c] [file]    Count lines, words, and characters\n"
            "  history [N]             Show executed command history\n"
            "  clear                   Clear terminal screen\n"
            "  help                    Display this help message\n"
            "  exit                    Exit the CLI shell session\n"
            "\n"
            "I/O Redirection & Piping Operators:\n"
            "  cmd > file              Overwrite file with command stdout\n"
            "  cmd >> file             Append command stdout to file\n"
            "  cmd < file              Feed file contents into command stdin\n"
            "  cmd1 | cmd2 | cmd3      Pipe stdout of each stage into stdin of next\n"
        )

    def _cmd_clear(self, args: List[str], stdin_data: str) -> str:
        """Signal the frontend (CLI or Dashboard) to clear the screen."""
        self._clear_flag = True
        return ""

    def _cmd_exit(self, args: List[str], stdin_data: str) -> str:
        """Signal the CLI to exit gracefully."""
        self._exit_flag = True
        return "Goodbye! Exiting Simple Shell.\n"

    # =========================================================================
    # Dashboard Analytics, Workspace Explorer & Export Helpers
    # =========================================================================

    def get_stats(self) -> Dict[str, Any]:
        """Compute live summary metrics for the Analytics Panel."""
        total = len(self.logs)
        success_count = sum(1 for r in self.logs if r.status == "SUCCESS")
        error_count = total - success_count
        piped_count = sum(1 for r in self.logs if r.has_pipe)
        redirected_count = sum(1 for r in self.logs if r.has_redirection)
        avg_ms = (
            round(sum(r.duration_ms for r in self.logs) / total, 3)
            if total > 0
            else 0.0
        )
        success_rate = round((success_count / total) * 100, 1) if total > 0 else 100.0

        return {
            "total_commands": total,
            "success_count": success_count,
            "error_count": error_count,
            "success_rate": success_rate,
            "piped_commands": piped_count,
            "redirected_commands": redirected_count,
            "avg_duration_ms": avg_ms,
        }

    def get_workspace_tree(self) -> Dict[str, Any]:
        """Build a recursive JSON tree of sandbox_workspace/ for the Workspace Explorer."""

        def build_node(path: Path) -> Dict[str, Any]:
            rel = path.relative_to(self.root_dir)
            rel_posix = "." if str(rel) == "." else rel.as_posix()
            virtual_path = "~/sandbox" if rel_posix == "." else f"~/sandbox/{rel_posix}"

            if path.is_dir():
                children = sorted(
                    path.iterdir(),
                    key=lambda p: (not p.is_dir(), p.name.lower()),
                )
                return {
                    "name": "sandbox_workspace" if rel_posix == "." else path.name,
                    "type": "directory",
                    "rel_path": rel_posix,
                    "virtual_path": virtual_path,
                    "is_cwd": path.resolve() == self.cwd.resolve(),
                    "children": [build_node(child) for child in children],
                }
            else:
                info = path.stat()
                return {
                    "name": path.name,
                    "type": "file",
                    "rel_path": rel_posix,
                    "virtual_path": virtual_path,
                    "size_bytes": info.st_size,
                    "modified": datetime.fromtimestamp(info.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                }

        return build_node(self.root_dir)

    def read_workspace_file(self, rel_path: str) -> Dict[str, Any]:
        """Safely read a sandbox file's contents for live preview in the dashboard."""
        candidate = (self.root_dir / rel_path).resolve()
        try:
            candidate.relative_to(self.root_dir)
        except ValueError:
            raise ShellExecutionError("Permission denied: file outside sandbox")

        if not candidate.exists() or not candidate.is_file():
            raise ShellExecutionError(f"File not found: {rel_path}")

        content = candidate.read_text(encoding="utf-8", errors="replace")
        return {
            "name": candidate.name,
            "rel_path": rel_path,
            "size_bytes": candidate.stat().st_size,
            "content": content,
        }

    def export_logs_json(self) -> str:
        """Serialize all command execution logs as formatted JSON."""
        return json.dumps([rec.to_dict() for rec in self.logs], indent=2)

    def export_logs_csv(self) -> str:
        """Serialize command execution logs into a clean CSV report."""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "ID",
            "Timestamp",
            "CWD",
            "Command",
            "Stages",
            "HasPipe",
            "HasRedirection",
            "DurationMs",
            "Status",
            "ErrorStage",
            "Stderr",
        ])
        for rec in self.logs:
            writer.writerow([
                rec.id,
                rec.timestamp,
                rec.cwd,
                rec.raw_input,
                len(rec.parsed_stages),
                rec.has_pipe,
                rec.has_redirection,
                rec.duration_ms,
                rec.status,
                rec.error_stage or "",
                rec.stderr,
            ])
        return output.getvalue()

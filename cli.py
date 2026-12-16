"""
Classic Terminal CLI for Simple Shell (OS Course Project)
=========================================================
Usage:
    python cli.py             # Normal interactive REPL
    python cli.py --trace     # Print Lexer, Parser & Executor traces for every command
    python cli.py --reset     # Reset sandbox_workspace/ to initial 3 starter files
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Ensure project root is importable regardless of working directory
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.shell_engine import ExecutionRecord, ShellEngine


# ANSI color helpers (gracefully enabled on Windows 10/11 terminals)
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[36m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    MAGENTA = "\033[35m"
    BLUE = "\033[34m"


TOKEN_COLORS = {
    "COMMAND": Colors.CYAN,
    "ARG": Colors.GREEN,
    "PIPE": Colors.MAGENTA,
    "REDIRECT_OUT": Colors.YELLOW,
    "REDIRECT_APPEND": Colors.YELLOW,
    "REDIRECT_IN": Colors.BLUE,
}


def enable_ansi_windows() -> None:
    """Enable ANSI escape sequence rendering on Windows consoles."""
    if os.name == "nt":
        os.system("")


def print_banner(engine: ShellEngine, trace_mode: bool) -> None:
    """Display startup banner for the interactive CLI."""
    print(f"{Colors.CYAN}{Colors.BOLD}" + "=" * 62 + Colors.RESET)
    print(f"{Colors.CYAN}{Colors.BOLD}  Simple Shell — OS Command-Line Interpreter (CLI Mode){Colors.RESET}")
    print(f"{Colors.CYAN}{Colors.BOLD}" + "=" * 62 + Colors.RESET)
    print(f"  Sandbox Root : {Colors.DIM}{engine.root_dir}{Colors.RESET}")
    print(
        f"  Trace Mode   : "
        f"{Colors.GREEN + 'ENABLED' if trace_mode else Colors.DIM + 'OFF (start with --trace to inspect stages)'}"
        f"{Colors.RESET}"
    )
    print(f"  Tip          : Type {Colors.BOLD}help{Colors.RESET} for commands, or {Colors.BOLD}exit{Colors.RESET} to quit.")
    print("-" * 62)


def print_trace(record: ExecutionRecord) -> None:
    """Print detailed OS execution pipeline trace (Stage 1 -> Stage 2 -> Stage 3)."""
    print(f"\n{Colors.DIM}┌── Execution Trace (ID #{record.id} | {record.duration_ms:.3f} ms) ──{Colors.RESET}")

    # Stage 1: Lexer / Tokens
    if record.tokens:
        badges = []
        for tok in record.tokens:
            color = TOKEN_COLORS.get(tok["type"], Colors.RESET)
            badges.append(f"{color}[{tok['type']}: {tok['value']!r}]{Colors.RESET}")
        print(f"{Colors.DIM}│{Colors.RESET} {Colors.BOLD}Stage 1 (Lexer):{Colors.RESET}  " + " ".join(badges))
    else:
        print(f"{Colors.DIM}│{Colors.RESET} {Colors.BOLD}Stage 1 (Lexer):{Colors.RESET}  (stopped before tokenizing)")

    # Stage 2: Parser / CommandNode pipeline
    if record.parsed_stages:
        print(f"{Colors.DIM}│{Colors.RESET} {Colors.BOLD}Stage 2 (Parser):{Colors.RESET} {len(record.parsed_stages)} pipeline stage(s)")
        for idx, stage in enumerate(record.parsed_stages, start=1):
            redir_parts = []
            if stage["input_file"]:
                redir_parts.append(f"stdin < {stage['input_file']}")
            if stage["output_file"]:
                op = ">>" if stage["append_mode"] else ">"
                redir_parts.append(f"stdout {op} {stage['output_file']}")
            redir_str = f"  ({', '.join(redir_parts)})" if redir_parts else ""
            print(
                f"{Colors.DIM}│{Colors.RESET}   Stage {idx}: "
                f"CommandNode(command={stage['command']!r}, args={stage['args']}){redir_str}"
            )
    else:
        print(f"{Colors.DIM}│{Colors.RESET} {Colors.BOLD}Stage 2 (Parser):{Colors.RESET} (no stages produced)")

    # Stage 3: Executor stream trace
    if record.stage_traces:
        print(f"{Colors.DIM}│{Colors.RESET} {Colors.BOLD}Stage 3 (Executor):{Colors.RESET}")
        for st in record.stage_traces:
            print(
                f"{Colors.DIM}│{Colors.RESET}   [{st['stage_index']}] {st['command']}: "
                f"{st['stdin_source']} ({st['stdin_bytes']}B) -> {st['stdout_target']} ({st['stdout_bytes']}B)"
            )

    status_color = Colors.GREEN if record.status == "SUCCESS" else Colors.RED
    err_info = f" at {record.error_stage}" if record.error_stage else ""
    print(f"{Colors.DIM}└── Status: {status_color}{record.status}{err_info}{Colors.RESET}\n")


def run_repl(trace_mode: bool = False, reset_workspace: bool = False) -> None:
    """Run the Read-Eval-Print Loop (REPL)."""
    enable_ansi_windows()
    engine = ShellEngine()
    if reset_workspace:
        engine.reset_workspace()

    print_banner(engine, trace_mode)

    while True:
        try:
            prompt = f"{Colors.GREEN}{Colors.BOLD}{engine.get_prompt()}{Colors.RESET}"
            raw_cmd = input(prompt)
        except KeyboardInterrupt:
            print("^C")
            continue
        except EOFError:
            print("\nExiting Simple Shell.")
            break

        if not raw_cmd.strip():
            continue

        record = engine.run_command(raw_cmd)

        if record.clear_screen:
            os.system("cls" if os.name == "nt" else "clear")
            print_banner(engine, trace_mode)
            continue

        if trace_mode:
            print_trace(record)

        if record.stdout:
            print(record.stdout, end="" if record.stdout.endswith("\n") else "\n")

        if record.stderr:
            stage_tag = f" [{record.error_stage}]" if record.error_stage else ""
            print(f"{Colors.RED}Error{stage_tag}: {record.stderr}{Colors.RESET}")

        if record.exit_requested:
            break


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Simple Shell — Classic Terminal CLI (OS Course Project)"
    )
    parser.add_argument(
        "--trace",
        action="store_true",
        help="Print Stage 1 (Lexer), Stage 2 (Parser), and Stage 3 (Executor) trace on every command",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset sandbox_workspace/ to its initial 3 sample files on startup",
    )
    args = parser.parse_args()
    run_repl(trace_mode=args.trace, reset_workspace=args.reset)


if __name__ == "__main__":
    main()

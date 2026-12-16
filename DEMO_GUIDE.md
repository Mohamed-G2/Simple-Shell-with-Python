# Simple Shell — Live OS Oral Demo Guide

A crisp, ready-to-use script for presenting and defending the **Simple Shell (Command-Line Interpreter)** project live.

---

## 1. Quick Launch (Before You Start)

- **Web Dashboard Mode (Recommended for Live Presentation):**
  Double-click **`run_dashboard.bat`** (or run `python server.py`).
  Opens automatically at **`http://localhost:8080`**.
- **Classic Terminal CLI Mode (With Live Trace):**
  Run **`python cli.py --trace`** (or double-click `run_cli.bat`).
- **Clean Reset Anytime:**
  Click **"Reset Sandbox"** in the top-right bar of the dashboard to restore `sandbox_workspace/` back to the 3 starter files (`welcome.txt`, `students.txt`, `logs.txt`).

---

## 2. Two-Minute Oral Explanation Script (Tokenizer & Parser)

Use this exact flow when the instructor asks: *"Walk me through how your shell turns a typed string into executed commands."*

### Step A — Overview of the Shell REPL (20 seconds)
> "A shell is a user-space command interpreter sitting between the user and the operating system's filesystem and process/stream primitives. Our shell follows a classic 4-stage pipeline inside `src/shell_engine.py`: **Tokenize (Lex) → Parse → Execute → Log**. Every command produces a structured `ExecutionRecord` that feeds our real-time visualizer."

### Step B — Stage 1: Tokenizer / Lexer (`tokenize(raw_cmd)`) (45 seconds)
> "When a user types a raw string like `cat students.txt | grep Ahmed > result.txt`, the **Lexer** scans the input character-by-character:
> 1. It skips whitespace between arguments, **except inside single or double quotes** (so `echo "hello world"` stays one single argument token). If a quote is left open, the Lexer immediately raises a `ShellSyntaxError` at stage `LEXER`.
> 2. It recognizes shell operators even without surrounding spaces—checking the 2-character operator `>>` before single-character `>`, `<`, and `|`.
> 3. Finally, it labels every token semantically based on grammar position: the first word of each pipeline segment is tagged `COMMAND`, operators are tagged `PIPE`, `REDIRECT_OUT`, `REDIRECT_APPEND`, or `REDIRECT_IN`, and arguments or filenames are tagged `ARG`."

### Step C — Stage 2: Parser (`parse(tokens)`) (45 seconds)
> "Next, the **Parser** converts that flat list of tokens into a structured pipeline—a list of **`CommandNode`** objects. Each `CommandNode` stores five clean attributes: `command`, `args`, `input_file`, `output_file`, and `append_mode`.
> - Whenever the parser sees `|`, it finishes the current `CommandNode` and starts a new pipeline stage.
> - Whenever it sees `<`, `>`, or `>>`, it attaches the next token as `input_file` or `output_file` (setting `append_mode=True` for `>>`).
> - Before execution ever starts, the parser catches syntax errors cleanly—such as a missing filename after `>`, a leading or trailing `|`, or empty commands between pipes like `ls | | wc`."

### Step D — Stage 3: Executor (`execute(pipeline)`) (10 seconds)
> "Finally, the **Executor** loops through the `CommandNode` pipeline, feeding each stage's `stdout` into the next stage's `stdin` buffer for pipes, or reading/writing sandbox files for `<`, `>`, and `>>`, and records timing and status into the live Analytics Dashboard."

---

## 3. Five Ready-to-Paste Live Demo Commands

Run these 5 commands in order (either by typing/pasting into the terminal or clicking the **One-Click Demo Presets**):

### Demo 1 — Core File & Directory Navigation (`ls`, `mkdir`, `cd`)
```text
ls -la
mkdir lab_demo
cd lab_demo
pwd
cd ..
```
- **What to point out:** The **Live Workspace Explorer** updates immediately when `lab_demo/` is created and shifts the green `CWD` badge as `cd` changes directory. Note that `cd` *must* be a built-in shell command because it mutates the shell's own working directory state.

### Demo 2 — Output Overwrite & Append Redirection (`>`, `>>`) + Quotes
```text
echo "OS Project: Simple Shell" > notes.txt
echo "Second line appended safely" >> notes.txt
cat notes.txt
```
- **What to point out:** In Stage 2 (Lexer), `"OS Project: Simple Shell"` stays a single emerald `ARG` token despite the spaces. In Stage 3 (Parser), `>` sets `append_mode: false` and `>>` sets `append_mode: true`. Click `notes.txt` in the Workspace Explorer to preview its live contents.

### Demo 3 — Input Redirection (`<`)
```text
cat < notes.txt
```
- **What to point out:** `cat` receives zero filename arguments; instead, the Executor reads `notes.txt` into `stage_stdin` (`in: file:notes.txt`) and passes it to `cat`.

### Demo 4 — Multi-Stage Piping (`|`) + Redirection (`>`)
```text
cat students.txt | grep Ali | wc
cat students.txt | grep Ahmed > result.txt
cat result.txt
```
- **What to point out:** In the **Live Execution Flow Visualizer**, trace Stage 3 (Parser) showing 3 chained `CommandNode` objects (`cat → grep → wc`), and Stage 4 (Executor) showing exact byte counts flowing through the pipe (`stdout → pipe → stdin`). Then show how the second command combines piping and file redirection (`> result.txt`).

### Demo 5 — Syntax & Security Error Handling
```text
echo hello >
ls | | wc
cd ../../outside
```
- **What to point out:** Watch the Visualizer turn **red on the exact stage that caught the error**: `PARSER` catches missing filenames and empty pipe stages before execution ever runs, while `EXECUTOR` blocks sandbox escape attempts (`Permission denied`) and logs `ERROR` status in the Analytics Table.

---

## 4. Quick Answers to Likely Oral Exam Questions

| Question | Crisp 1-Sentence Answer |
| :--- | :--- |
| **Why implement commands in Python instead of calling `cmd.exe`?** | It guarantees identical cross-platform behavior on Windows/Linux/macOS, lets us sandbox every file path safely inside `sandbox_workspace/`, and makes every OS stage transparent and traceable. |
| **Why must `cd` be a built-in command in real OS shells?** | If `cd` ran in a forked child process, changing the child's directory would disappear as soon as the child exits; the shell process itself must call `chdir` (update `self.cwd`). |
| **What is the difference between `>` and `>>`?** | Both redirect `stdout` to a file, but `>` opens the file in truncate/overwrite mode (`'w'`) whereas `>>` opens it in append mode (`'a'`). |
| **How does a pipe `|` work conceptually in an OS?** | It creates an unidirectional in-memory stream connecting the standard output (`stdout`, fd 1) of stage *N* directly into the standard input (`stdin`, fd 0) of stage *N+1*. |
| **Where are execution logs stored and how can they be inspected?** | Every command produces an `ExecutionRecord` dataclass stored in `ShellEngine.logs`, queryable via the dashboard search bar, replayable in the 5-stage visualizer, and exportable to JSON or CSV. |

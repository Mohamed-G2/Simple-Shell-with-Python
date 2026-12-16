"""
Automated Unit & Integration Tests for Simple Shell (OS Course Project)
=======================================================================
Verifies:
  - Stage 1 (Tokenizer / Lexer): quotes, operators, token labels, unclosed quotes
  - Stage 2 (Parser): CommandNode pipelines, redirection flags, syntax errors
  - Stage 3 (Executor): ls (-l, -a), cd, mkdir (-p), cat, pwd, echo, touch, rm, grep, wc, history, help
  - I/O Redirection & Piping: >, >>, <, multi-stage |, combined | and >
  - Sandbox boundary security & ExecutionRecord logging / JSON & CSV export
  - Live HTTP API verification via server.py
"""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from server import create_server
from src.shell_engine import ShellEngine, ShellSyntaxError, parse, tokenize


class TestLexerAndParser(unittest.TestCase):
    def test_tokenize_quotes_and_operators(self) -> None:
        tokens = tokenize('echo "hello world" > greeting.txt')
        self.assertEqual(
            [(t.type, t.value) for t in tokens],
            [
                ("COMMAND", "echo"),
                ("ARG", "hello world"),
                ("REDIRECT_OUT", ">"),
                ("ARG", "greeting.txt"),
            ],
        )

    def test_tokenize_pipeline_without_spaces(self) -> None:
        tokens = tokenize("cat students.txt|grep Ahmed>>out.txt")
        self.assertEqual(
            [(t.type, t.value) for t in tokens],
            [
                ("COMMAND", "cat"),
                ("ARG", "students.txt"),
                ("PIPE", "|"),
                ("COMMAND", "grep"),
                ("ARG", "Ahmed"),
                ("REDIRECT_APPEND", ">>"),
                ("ARG", "out.txt"),
            ],
        )

    def test_tokenize_unclosed_quote_raises(self) -> None:
        with self.assertRaises(ShellSyntaxError) as ctx:
            tokenize('echo "never closed')
        self.assertEqual(ctx.exception.stage, "LEXER")

    def test_parse_pipeline_and_redirection(self) -> None:
        tokens = tokenize("cat students.txt | grep Ahmed > result.txt")
        nodes = parse(tokens)
        self.assertEqual(len(nodes), 2)
        self.assertEqual(nodes[0].command, "cat")
        self.assertEqual(nodes[0].args, ["students.txt"])
        self.assertEqual(nodes[1].command, "grep")
        self.assertEqual(nodes[1].args, ["Ahmed"])
        self.assertEqual(nodes[1].output_file, "result.txt")
        self.assertFalse(nodes[1].append_mode)

    def test_parse_syntax_errors(self) -> None:
        invalid_cmds = [
            "echo hi >",
            "echo hi >>",
            "cat <",
            "| ls",
            "ls |",
            "ls | | wc",
            "> only_redirect.txt",
        ]
        for bad in invalid_cmds:
            with self.subTest(cmd=bad):
                with self.assertRaises(ShellSyntaxError) as ctx:
                    parse(tokenize(bad))
                self.assertEqual(ctx.exception.stage, "PARSER")


class TestShellEngineExecution(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.engine = ShellEngine(workspace_root=Path(self._tmp.name) / "sandbox")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_starter_files_created(self) -> None:
        rec = self.engine.run_command("ls")
        self.assertEqual(rec.status, "SUCCESS")
        self.assertIn("welcome.txt", rec.stdout)
        self.assertIn("students.txt", rec.stdout)
        self.assertIn("logs.txt", rec.stdout)

    def test_ls_flags(self) -> None:
        self.engine.run_command("touch .hidden_file")
        rec_plain = self.engine.run_command("ls")
        self.assertNotIn(".hidden_file", rec_plain.stdout)

        rec_all = self.engine.run_command("ls -a")
        self.assertIn(".hidden_file", rec_all.stdout)
        self.assertIn("..", rec_all.stdout)

        rec_long = self.engine.run_command("ls -la")
        self.assertIn("total ", rec_long.stdout)
        self.assertIn("students.txt", rec_long.stdout)

    def test_mkdir_cd_pwd_and_sandbox_escape_blocked(self) -> None:
        self.assertEqual(self.engine.run_command("mkdir lab_demo").status, "SUCCESS")
        self.assertEqual(self.engine.run_command("cd lab_demo").status, "SUCCESS")
        self.assertEqual(self.engine.run_command("pwd").stdout.strip(), "~/sandbox/lab_demo")

        self.assertEqual(self.engine.run_command("cd ..").status, "SUCCESS")
        self.assertEqual(self.engine.run_command("pwd").stdout.strip(), "~/sandbox")

        # Sandbox escape must be blocked cleanly
        escape = self.engine.run_command("cd ../../outside")
        self.assertEqual(escape.status, "ERROR")
        self.assertEqual(escape.error_stage, "EXECUTOR")
        self.assertIn("Permission denied", escape.stderr)

    def test_redirection_overwrite_append_and_input(self) -> None:
        r1 = self.engine.run_command('echo "Line One" > notes.txt')
        self.assertEqual(r1.status, "SUCCESS")
        self.assertTrue(r1.has_redirection)

        r2 = self.engine.run_command('echo "Line Two" >> notes.txt')
        self.assertEqual(r2.status, "SUCCESS")

        r3 = self.engine.run_command("cat < notes.txt")
        self.assertEqual(r3.status, "SUCCESS")
        self.assertEqual(r3.stdout, "Line One\nLine Two\n")

        # Overwrite replaces prior lines
        self.engine.run_command('echo "Fresh" > notes.txt')
        self.assertEqual(self.engine.run_command("cat notes.txt").stdout, "Fresh\n")

    def test_multi_stage_pipe_and_combined_redirect(self) -> None:
        r_pipe = self.engine.run_command("cat students.txt | grep Ali | wc")
        self.assertEqual(r_pipe.status, "SUCCESS")
        self.assertTrue(r_pipe.has_pipe)
        self.assertEqual(len(r_pipe.parsed_stages), 3)
        self.assertIn("3 lines", r_pipe.stdout)

        r_combo = self.engine.run_command("cat students.txt | grep Ahmed > result.txt")
        self.assertEqual(r_combo.status, "SUCCESS")
        self.assertTrue(r_combo.has_pipe)
        self.assertTrue(r_combo.has_redirection)

        r_read = self.engine.run_command("cat result.txt")
        self.assertEqual(len(r_read.stdout.splitlines()), 3)
        self.assertIn("Ahmed Hassan", r_read.stdout)

    def test_bonus_commands_and_exports(self) -> None:
        self.assertEqual(self.engine.run_command("touch temp.txt").status, "SUCCESS")
        self.assertEqual(self.engine.run_command("rm temp.txt").status, "SUCCESS")
        self.assertEqual(self.engine.run_command("mkdir -p nested/sub").status, "SUCCESS")
        self.assertEqual(self.engine.run_command("rm -r nested").status, "SUCCESS")
        self.assertEqual(self.engine.run_command("help").status, "SUCCESS")
        self.assertIn("touch temp.txt", self.engine.run_command("history").stdout)

        # Verify grep flags (-i, -n) and wc flags (-l)
        g_rec = self.engine.run_command("grep -in error logs.txt")
        self.assertEqual(g_rec.status, "SUCCESS")
        self.assertIn("ERROR", g_rec.stdout)

        wc_rec = self.engine.run_command("cat students.txt | grep Ali | wc -l")
        self.assertEqual(wc_rec.status, "SUCCESS")
        self.assertEqual(wc_rec.stdout.strip(), "3 lines")

        # Verify clear and exit flags
        self.assertTrue(self.engine.run_command("clear").clear_screen)
        self.assertTrue(self.engine.run_command("exit").exit_requested)

        stats = self.engine.get_stats()
        self.assertGreaterEqual(stats["total_commands"], 9)
        self.assertEqual(stats["success_rate"], 100.0)

        exported_json = json.loads(self.engine.export_logs_json())
        self.assertEqual(len(exported_json), stats["total_commands"])

        exported_csv = self.engine.export_logs_csv()
        self.assertIn("Timestamp,CWD,Command", exported_csv)


class TestDashboardHTTPAPI(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        engine = ShellEngine(workspace_root=Path(self._tmp.name) / "sandbox")
        self.server = create_server(host="127.0.0.1", port=0, engine=engine)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self._tmp.cleanup()

    def test_http_endpoints_return_valid_traces_and_logs(self) -> None:
        base = f"http://127.0.0.1:{self.port}"

        # 1. Serve HTML dashboard
        with urlopen(f"{base}/") as resp:
            self.assertEqual(resp.status, 200)
            html = resp.read().decode("utf-8")
            self.assertIn("Simple Shell", html)

        # 2. POST /api/execute
        req = Request(
            f"{base}/api/execute",
            data=json.dumps({"command": "cat students.txt | grep Ali | wc"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
            payload = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(payload["record"]["status"], "SUCCESS")
            self.assertEqual(len(payload["record"]["parsed_stages"]), 3)
            self.assertIn("3 lines", payload["record"]["stdout"])
            self.assertEqual(payload["stats"]["piped_commands"], 1)

        # 3. GET /api/logs
        with urlopen(f"{base}/api/logs") as resp:
            logs_data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(len(logs_data["logs"]), 1)

        # 4. GET /api/logs/export?format=csv
        with urlopen(f"{base}/api/logs/export?format=csv") as resp:
            csv_text = resp.read().decode("utf-8")
            self.assertIn("cat students.txt | grep Ali | wc", csv_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Black-box tests: all transcript roots (including default ones) live in a fake home."""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("extract_cli_logs.py").resolve()


def claude(role, content, **fields):
    return dict(type=role, message={"content": content}, **fields)


def codex(role, content, **fields):
    return dict(type="response_item", payload=dict(type="message", role=role, content=content), **fields)


def agy_user(content, source="USER_EXPLICIT"):
    return dict(type="USER_INPUT", source=source, content=content)


class ExtractTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.roots = {"claude": self.home / ".claude/projects", "codex": self.home / ".codex/sessions",
                      "agy": self.home / ".gemini/antigravity-cli/brain"}
        self.repo = self.home / "work"
        self.now = datetime.now(timezone.utc) - timedelta(seconds=10)

    def stamp(self, days):
        return (self.now - timedelta(days=days)).isoformat().replace("+00:00", "Z")

    def log(self, cli, sid, *events):
        names = {"claude": f"project/{sid}.jsonl", "codex": f"2025/01/02/{sid}.jsonl",
                 "agy": f"{sid}/.system_generated/logs/transcript.jsonl"}
        path = self.roots[cli] / names[cli]
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as stream:
            for event in events:
                stream.write((event if isinstance(event, bytes) else json.dumps(event).encode()) + b"\n")
        # Avoid filesystem clock precision affecting a no-timestamp fixture at the window end.
        os.utime(path, (self.now.timestamp(),) * 2)
        return path

    def run_cli(self, *args, defaults=False, check=True):
        roots = [] if defaults else [arg for cli, path in self.roots.items()
                                     for arg in (f"--{cli}-dir", path)]
        return subprocess.run([sys.executable, SCRIPT, *roots, *map(str, args)], check=check,
                              env=dict(os.environ, HOME=str(self.home), PYTHONDONTWRITEBYTECODE="1"),
                              capture_output=True, text=True)

    def data(self, *args, **kwargs):
        return json.loads(self.run_cli("--format", "json", *args, **kwargs).stdout)

    def test_claude_allowlist_and_malformed_lines(self):
        self.log("claude", "c", b"incomplete{", [], None, b"\xff", {"cwd": ""},
                 claude("user", [{"type": "tool_result", "content": "private #no-memory"},
                                 {"type": "text", "text": "one"}, {"type": "text", "text": "two"}],
                        cwd=str(self.repo)),
                 claude("assistant", [{"type": k, "text": "secret"}
                                      for k in ("thinking", "redacted_thinking", "tool_use")]
                        + [{"type": "text", "text": "reply"}], cwd="/different"),
                 claude("user", "plain"), claude("assistant", "plain reply"))
        s, = self.data(defaults=True)["sessions"]
        self.assertEqual((s["session_id"], s["repo"]), ("c", str(self.repo.resolve())))
        self.assertEqual([t["text"] for t in s["turns"]], ["one\ntwo", "reply", "plain", "plain reply"])

    def test_codex_visible_roles_and_wrappers(self):
        wrappers = "\n".join(f"<{tag} mode='x'>secret\nsecret</{tag}>" for tag in
                             ("CODEX_INTERNAL_CONTEXT", "environment_context", "INSTRUCTIONS",
                              "permissions", "collaboration_mode"))
        ignored = [dict(type="response_item", payload=dict(type=k, role="user", content="secret"))
                   for k in ("reasoning", "function_call", "function_call_output", "world_state")]
        self.log("codex", "rollout", dict(type="turn_context", payload={"cwd": "/wrong"}),
                 dict(type="session_meta", payload=dict(id="actual", runtime_workspace_roots=[str(self.repo)])),
                 codex("user", wrappers), codex("user", [{"type": "input_text", "text": wrappers + "ask"},
                        {"type": "output_text", "text": "secret"}]), codex("developer", "secret"),
                 dict(type="event_msg", payload={"type": "user_message", "message": "secret"}), *ignored,
                 codex("assistant", [{"type": "output_text", "text": "answer"},
                                     {"type": "input_text", "text": "secret"}]), codex("user", "follow-up"))
        s, = self.data("--repo", self.repo)["sessions"]
        self.assertEqual(s["session_id"], "actual")
        self.assertEqual(s["turns"], [{"role": "user", "text": "ask"}, {"role": "assistant", "text": "answer"},
                                      {"role": "user", "text": "follow-up"}])

    def test_codex_injected_headings_and_aborted_turns(self):
        heading = "# AGENTS.md instructions for /path/to/repo"
        aborted = '<turn_aborted reason="stop">interrupted\ncommand</turn_aborted>'
        fake = heading + "\n<INSTRUCTIONS>internal</INSTRUCTIONS>\n" + aborted
        self.log("codex", "injected", codex("user", fake), codex("assistant", "not a conversation"))
        self.log("codex", "mixed", codex("user", "question\n" + fake + "\ncontinued"), codex("assistant", heading))
        s, = self.data()["sessions"]
        self.assertEqual(s["session_id"], "mixed")
        self.assertEqual(s["turns"], [{"role": "user", "text": "question\n\ncontinued"},
                                      {"role": "assistant", "text": heading}])

    def test_agy_visible_requests_and_workspaces(self):
        for n, label in enumerate(("Workspace: ", "Command Working Directory: ", "Active Workspaces:\n- ")):
            self.log("agy", str(n), dict(type="SYSTEM_MESSAGE", content=label + str(self.repo)),
                     agy_user("background", "AUTOMATIC"), dict(type="GENERIC", content="search_web dump"),
                     agy_user("junk<USER_REQUEST>first\nline</USER_REQUEST>junk<USER_REQUEST>second</USER_REQUEST>"),
                     agy_user("<ADDITIONAL_METADATA>secret\n</ADDITIONAL_METADATA>fallback<SYSTEM_MESSAGE>secret</SYSTEM_MESSAGE>"),
                     dict(type="PLANNER_RESPONSE", thinking="secret", tool_calls=["search_web"]),
                     dict(type="PLANNER_RESPONSE", content="visible", thinking="secret"))
        sessions = self.data("--repo", self.repo)["sessions"]
        self.assertEqual({s["session_id"] for s in sessions}, {"0", "1", "2"})
        for s in sessions:
            self.assertEqual([t["text"] for t in s["turns"]], ["first\nline\nsecond", "fallback", "visible"])

    def test_repo_realpath_and_component_boundary(self):
        self.repo.mkdir()
        alias = self.home / "alias"
        alias.symlink_to(self.repo, target_is_directory=True)
        for sid, cwd in (("root", alias), ("child", self.repo / "nested"), ("near", self.home / "work-copy")):
            self.log("codex", sid, dict(type="turn_context", payload=dict(cwd=str(cwd))), codex("user", sid))
        self.log("claude", "unknown", claude("user", "hello"))
        self.assertEqual({s["session_id"] for s in self.data("--repo", alias)["sessions"]}, {"root", "child"})
        self.assertEqual(len(self.data()["sessions"]), 4)

    def test_days_prefilter_and_per_turn_window(self):
        path = self.log("claude", "stale-file", claude("user", "recent", timestamp=self.stamp(0)))
        os.utime(path, ((self.now - timedelta(days=5)).timestamp(),) * 2)
        self.log("codex", "stale-message", codex("user", "old", timestamp=self.stamp(3)))
        self.log("agy", "mixed", dict(agy_user("old"), created_at=self.stamp(3)),
                 dict(agy_user("recent"), created_at=self.stamp(1)),
                 dict(type="PLANNER_RESPONSE", content="future", created_at=self.stamp(-1)))
        grace = self.log("claude", "grace", claude("user", "dated", timestamp=self.stamp(1)), claude("user", "undated"))
        os.utime(grace, ((self.now - timedelta(days=3)).timestamp(),) * 2)
        sessions = self.data("--days", 2)["sessions"]
        self.assertEqual({s["session_id"]: [t["text"] for t in s["turns"]] for s in sessions},
                         {"mixed": ["recent"], "grace": ["dated"]})

    def test_fractional_iso_timestamps_and_invalid_dates(self):
        second = self.now.strftime("%Y-%m-%dT%H:%M:%S")
        self.log("codex", "precision", codex("user", "nano", timestamp=second + ".123456789Z"),
                 codex("assistant", "tenths", timestamp=second + ".1+00:00"),
                 codex("user", "invalid", timestamp="not a timestamp"))
        s, = self.data()["sessions"]
        self.assertEqual([t["text"] for t in s["turns"]], ["nano", "tenths"])

    def test_privacy_precedes_all_turn_filters(self):
        self.log("claude", "past", claude("user", "public"),
                 claude("user", "```" + "x" * 1500 + " #No-Memory```", timestamp=self.stamp(60)))
        self.log("codex", "wrapper", codex("user", "public"), codex("user", "<permissions>#no-memory</permissions>"))
        self.log("agy", "tail", agy_user("public"), agy_user("x" * 1500 + " #NO-MEMORY"))
        self.log("claude", "ok", claude("user", "public"), claude("assistant", "#no-memory"))
        self.assertEqual([s["session_id"] for s in self.data()["sessions"]], ["ok"])

    def test_exclusion_list_uses_detected_ids(self):
        self.log("codex", "rollout", codex("user", "secret"), dict(type="session_meta", payload={"id": "skip"}))
        self.log("agy", "agy-id", agy_user("secret"))
        self.log("codex", "other", codex("user", "keep", session_id="fallback"))
        self.log("claude", "id#private", claude("user", "secret"))
        excludes = self.home / "exclusions"
        excludes.write_text("\n # comment\n skip \nagy-id\nid#private\n\n", encoding="utf-8")
        self.assertEqual([s["session_id"] for s in self.data("--exclude-file", excludes)["sessions"]], ["fallback"])
        missing = self.run_cli("--exclude-file", self.home / "missing", check=False)
        self.assertNotEqual(missing.returncode, 0)
        self.assertEqual(missing.stdout, "")

    def test_cleaning_precedes_individual_caps(self):
        fence = "```python\n" + "x" * 301 + "\n```"
        self.log("claude", "clean", claude("user", "  short   ```a```\n\n\n\n" + fence + " " + "y" * 100),
                 claude("assistant", "alpha\tbeta gamma"))
        s, = self.data("--max-user-chars", 70, "--max-assistant-chars", 10)["sessions"]
        user, reply = [t["text"] for t in s["turns"]]
        self.assertTrue(user.startswith(f"short ```a```\n\n[code block omitted: {len(fence)} chars] y"))
        self.assertEqual(len(user), 70)
        self.assertEqual(reply, "alpha bet…")

    def test_empty_sessions_and_missing_directories(self):
        self.assertEqual(self.data(defaults=True)["sessions"], [])
        self.log("codex", "empty", codex("assistant", "no user"), codex("user", "<INSTRUCTIONS>x</INSTRUCTIONS>"))
        self.log("claude", "empty", b"bad", claude("user", [{"type": "tool_result", "content": "secret"}]))
        self.assertEqual(self.data()["sessions"], [])

    def test_session_cap_keeps_earliest_turns_and_budgets_the_note(self):
        texts = [str(i) * 990 for i in range(5)]
        self.log("claude", "many", *(claude("user", text) for text in texts))
        for fmt in ("markdown", "json"):
            with self.subTest(fmt=fmt):
                def body(*args):
                    out = self.run_cli("--format", fmt, *args).stdout
                    if fmt == "markdown":
                        return out.split("\n\n", 1)[1].rstrip("\n")
                    s, = json.loads(out)["sessions"]
                    return json.dumps(s, ensure_ascii=False, separators=(",", ":"))
                clipped = body()
                self.assertLessEqual(len(clipped), 2500)
                self.assertIn(texts[0], clipped)
                self.assertIn(texts[1], clipped)
                self.assertNotIn(texts[2], clipped)
                self.assertIn("... (3 turns omitted)", clipped)
                self.assertEqual(body("--max-session-chars", len(clipped)), clipped)
                self.assertIn("... (4 turns omitted)", body("--max-session-chars", len(clipped) - 1))
                full = body("--max-session-chars", 0)
                self.assertIn(texts[-1], full)
                self.assertNotIn("omitted", full)
                self.assertEqual(body("--max-session-chars", len(full)), full)

    def test_session_cap_reserves_and_truncates_first_user(self):
        text = '中文"\\' * 200
        self.log("claude", "long", claude("assistant", "preface" * 80), claude("user", text),
                 claude("user", "later"))
        budget = 260
        for fmt in ("markdown", "json"):
            with self.subTest(fmt=fmt):
                out = self.run_cli("--format", fmt, "--max-session-chars", budget).stdout
                if fmt == "json":
                    s, = json.loads(out)["sessions"]
                    turn, = s["turns"]
                    self.assertEqual(turn["role"], "user")
                    snippet = turn["text"]
                    body = json.dumps(s, ensure_ascii=False, separators=(",", ":"))
                    self.assertEqual(s["note"], "... (2 turns omitted)")
                else:
                    body = out.split("\n\n", 1)[1].rstrip("\n")
                    _, user, note = body.splitlines()
                    self.assertTrue(user.startswith("User: "))
                    snippet = user[len("User: "):]
                    self.assertEqual(note, "... (2 turns omitted)")
                self.assertGreater(len(snippet), 1)
                self.assertTrue(snippet.endswith("…"))
                self.assertTrue(text.startswith(snippet[:-1]))
                self.assertLessEqual(len(body), budget)
        minimal = dict(s, turns=[dict(role="user", text=text[0])])
        exact = len(json.dumps(minimal, ensure_ascii=False, separators=(",", ":")))
        self.assertEqual(self.data("--max-session-chars", exact)["sessions"], [minimal])
        self.assertEqual(self.data("--max-session-chars", exact - 1)["omitted"], 1)

    def test_skip_oversized_session_without_starving_later_one(self):
        self.log("codex", "huge", codex("user", "x" * 1000, timestamp=self.stamp(0)))
        self.log("codex", "fits", codex("user", "short", timestamp=self.stamp(1)))
        for fmt in ("markdown", "json"):
            with self.subTest(fmt=fmt):
                out = self.run_cli("--format", fmt, "--max-chars", 350).stdout
                self.assertLessEqual(len(out), 350)
                self.assertIn("fits", out)
                self.assertNotIn("huge", out)
                if fmt == "json":
                    self.assertEqual(json.loads(out)["omitted"], 1)
                else:
                    self.assertIn("omitted=1", out)

    def test_json_keeps_literal_cjk_within_character_budget(self):
        text = "未解决的问题" * 50
        self.log("agy", "cjk", agy_user(text + "\ud800"))
        out = self.run_cli("--format", "json", "--max-chars", 650).stdout
        self.assertIn(text, out)
        self.assertEqual(json.loads(out)["sessions"][0]["turns"][0]["text"], text + "\ud800")
        self.assertLessEqual(len(out), 650)

    def test_round_robin_before_budget_with_a_codex_burst(self):
        self.log("agy", "a1", dict(agy_user("ask"), created_at=self.stamp(10)))
        self.log("claude", "c1", claude("user", "ask", timestamp=self.stamp(9)))
        self.log("codex", "x1", codex("user", "ask", timestamp=self.stamp(0)))
        # Measure exactly one round's envelope before adding more sessions.
        budget = len(self.run_cli("--format", "json").stdout)
        self.log("agy", "a2", dict(agy_user("ask"), created_at=self.stamp(11)))
        self.log("claude", "c2", claude("user", "ask", timestamp=self.stamp(12)))
        for i in (3, 4, 2):
            self.log("codex", f"x{i}", codex("user", "ask", timestamp=self.stamp(i)))
        full = self.data()
        self.assertEqual([s["session_id"] for s in full["sessions"]],
                         ["a1", "c1", "x1", "a2", "c2", "x2", "x3", "x4"])
        limited = self.data("--max-chars", budget)
        self.assertEqual(limited["sessions"], full["sessions"][:3])
        self.assertEqual(limited["counts"], {"claude": 1, "codex": 1, "agy": 1})
        self.assertEqual(limited["omitted"], 5)

    def test_output_order_counts_and_exact_budget(self):
        text = 'a "quoted" string\\🌿' * 4
        self.log("claude", "middle", claude("user", text, timestamp=self.stamp(2)))
        self.log("agy", "newest", dict(agy_user(text), created_at=self.stamp(1)))
        self.log("codex", "oldest", codex("user", text, timestamp=self.stamp(3)))
        for fmt in ("markdown", "json"):
            with self.subTest(fmt=fmt):
                def render(*options):
                    return self.run_cli("--format", fmt, *options).stdout
                full = render()
                self.assertLess(full.index("newest"), full.index("middle"))
                self.assertLess(full.index("middle"), full.index("oldest"))
                self.assertEqual(render("--max-chars", len(full)), full)
                budget = len(full) - 1
                output = render("--max-chars", budget)
                self.assertLessEqual(len(output), budget)
                self.assertNotIn("oldest", output)
                if fmt == "json":
                    obj = json.loads(output)
                    self.assertEqual(obj["omitted"], 1)
                    self.assertEqual(obj["counts"], {"claude": 1, "codex": 0, "agy": 1})
                    self.assertEqual([s["session_id"] for s in obj["sessions"]], ["newest", "middle"])
                    self.assertEqual(json.loads(render("--max-chars", 2)), {})
                else:
                    self.assertIn("omitted=1", output.splitlines()[0])
                    self.assertIn(f"## [{self.stamp(1)[:10]}] [agy] [unknown] (newest)\nUser: ", output)
                    self.assertIn("[claude] [unknown] (middle)", output)
                    self.assertEqual(render("--max-chars", 0), "")


if __name__ == "__main__":
    unittest.main()

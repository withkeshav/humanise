import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import MCP_PATH, ROOT


class McpProcess:
    def __init__(self):
        self.proc = subprocess.Popen(
            [sys.executable, str(MCP_PATH)],
            cwd=str(ROOT),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self.next_id = 1

    def send(self, message: dict) -> None:
        assert self.proc.stdin is not None
        self.proc.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()

    def send_raw(self, line: str) -> None:
        assert self.proc.stdin is not None
        self.proc.stdin.write(line + "\n")
        self.proc.stdin.flush()

    def read(self) -> dict:
        assert self.proc.stdout is not None
        line = self.proc.stdout.readline()
        if not line:
            stderr = self.proc.stderr.read() if self.proc.stderr else ""
            raise AssertionError(f"no response from MCP server; stderr={stderr!r}")
        return json.loads(line)

    def request(self, method: str, params=None) -> dict:
        request_id = self.next_id
        self.next_id += 1
        message = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            message["params"] = params
        self.send(message)
        response = self.read()
        assert response.get("id") == request_id, response
        return response

    def close(self) -> tuple[int, str, str]:
        assert self.proc.stdin is not None
        if not self.proc.stdin.closed:
            self.proc.stdin.close()
        self.proc.stdin = None
        try:
            stdout, stderr = self.proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            stdout, stderr = self.proc.communicate(timeout=5)
        return self.proc.returncode, stdout, stderr


class McpServerTests(unittest.TestCase):
    def test_initialize_notifications_list_and_all_four_tools(self):
        client = McpProcess()
        try:
            init = client.request(
                "initialize",
                {
                    "protocolVersion": "2025-11-25",
                    "capabilities": {},
                    "clientInfo": {"name": "test-client", "version": "1.0"},
                },
            )
            result = init["result"]
            self.assertEqual(result["protocolVersion"], "2025-11-25")
            self.assertEqual(result["serverInfo"]["name"], "humanise")
            self.assertIn("tools", result["capabilities"])

            client.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
            ping = client.request("ping")
            self.assertEqual(ping["result"], {})

            listed = client.request("tools/list")
            tools = listed["result"]["tools"]
            names = [tool["name"] for tool in tools]
            self.assertEqual(
                names,
                [
                    "humanise_lint",
                    "humanise_meaning_diff",
                    "humanise_citation_audit",
                    "humanise_patchwrite_check",
                    "humanise_format_disclosure",
                    "humanise_hygiene",
                    "humanise_inspect_metadata",
                    "humanise_similarity_check",
                    "humanise_query_pack",
                    "humanise_web_ingest",
                ],
            )
            for tool in tools:
                schema = tool["inputSchema"]
                self.assertEqual(schema["type"], "object")
                self.assertIn("properties", schema)
                self.assertIn("required", schema)
                self.assertTrue(tool["description"])

            lint_response = client.request(
                "tools/call",
                {
                    "name": "humanise_lint",
                    "arguments": {"text": "In today's fast-paced world, we delve into the robust tool."},
                },
            )
            lint_result = lint_response["result"]
            self.assertFalse(lint_result["isError"])
            self.assertIn("structuredContent", lint_result)
            self.assertTrue(lint_result["structuredContent"]["stock_words"])
            self.assertTrue(lint_result["content"][0]["text"])
            self.assertEqual(json.loads(lint_result["content"][0]["text"]), lint_result["structuredContent"])

            lint_allow = client.request(
                "tools/call",
                {
                    "name": "humanise_lint",
                    "arguments": {"text": "One \u2014 two.", "profile": "em_dash: allow"},
                },
            )
            self.assertFalse(
                any("Em dashes" in finding["message"] for finding in lint_allow["result"]["structuredContent"]["findings"])
            )

            diff_response = client.request(
                "tools/call",
                {
                    "name": "humanise_meaning_diff",
                    "arguments": {
                        "before": "The sample was 120 mg on 4 May 2024.",
                        "after": "The sample was 150 mg on 4 May 2024.",
                        "level": 2,
                        "domain": "general",
                    },
                },
            )
            diff_result = diff_response["result"]["structuredContent"]
            self.assertFalse(diff_result["passed"])
            self.assertGreaterEqual(diff_result["violations"], 1)
            self.assertTrue(any(item["category"] == "number" for item in diff_result["added"]))

            citation_response = client.request(
                "tools/call",
                {
                    "name": "humanise_citation_audit",
                    "arguments": {
                        "text": "Claim one (Smith, 2024).\n\n## References\n\nJones, A. (2020). Title."
                    },
                },
            )
            citation_result = citation_response["result"]["structuredContent"]
            self.assertTrue(citation_result["citation_audit"]["missing_references"])
            self.assertTrue(citation_result["citation_audit"]["uncited_references"])

            patch_response = client.request(
                "tools/call",
                {
                    "name": "humanise_patchwrite_check",
                    "arguments": {
                        "draft": "Our report says the market opened early and traders gathered beside the river before sunrise.",
                        "sources": [
                            {"name": "source.md", "text": "The market opened early and traders gathered beside the river before sunrise."}
                        ],
                    },
                },
            )
            patch_result = patch_response["result"]["structuredContent"]
            self.assertFalse(patch_result["passed"])
            self.assertGreaterEqual(patch_result["count"], 1)

            disclosure_default = client.request(
                "tools/call",
                {
                    "name": "humanise_format_disclosure",
                    "arguments": {
                        "origin": "ai-draft",
                        "changes": "edited the methods section and checked citations",
                        "template": "icmje",
                        "date": "2026-12-22",
                    },
                },
            )
            default_record = disclosure_default["result"]["structuredContent"]
            self.assertFalse(default_record["human_reviewed"])
            self.assertFalse(default_record["responsibility_confirmed"])
            self.assertIn("[writer to confirm]", default_record["disclosure"])
            self.assertIn("[writer to confirm]", default_record["human_editorial_review"])
            self.assertIn("[writer to confirm]", default_record["editorial_responsibility"])
            self.assertEqual(default_record["tool"], "AI writing assistant")

            disclosure_confirmed = client.request(
                "tools/call",
                {
                    "name": "humanise_format_disclosure",
                    "arguments": {
                        "origin": "writer-draft",
                        "changes": "edited section 2 for clarity",
                        "template": "eu-ai-act-art50",
                        "date": "2026-12-22",
                        "sources": "supplied report, appendix A",
                        "human_reviewed": True,
                        "responsibility_confirmed": True,
                    },
                },
            )
            confirmed_record = disclosure_confirmed["result"]["structuredContent"]
            self.assertTrue(confirmed_record["human_reviewed"])
            self.assertTrue(confirmed_record["responsibility_confirmed"])
            self.assertNotIn("[writer to confirm]", confirmed_record["disclosure"])
            self.assertEqual(confirmed_record["attestation"]["provision"], "Regulation (EU) 2024/1689, Article 50(4), second subparagraph")
            self.assertIn("not legal advice", confirmed_record["disclosure"])
        finally:
            code, _stdout, _stderr = client.close()
        self.assertEqual(code, 0)

    def test_profile_and_scoped_patchwriting_tools(self):
        rhythm_text = " ".join([
            "The team reviewed the survey data carefully and found that most respondents preferred shorter reports.",
            "The team reviewed the interview notes carefully and found that most managers preferred clearer summaries.",
            "The team reviewed the workshop feedback carefully and found that most clients preferred simpler updates.",
            "The team reviewed the monthly accounts carefully and found that most partners preferred earlier briefings.",
            "The team reviewed the support tickets carefully and found that most users preferred shorter replies.",
            "The team reviewed the project schedule carefully and found that most suppliers preferred firmer dates. We delve into it.",
        ])
        client = McpProcess()
        try:
            def lint_call(arguments):
                response = client.request("tools/call", {"name": "humanise_lint", "arguments": arguments})
                self.assertFalse(response["result"]["isError"], response)
                return response["result"]["structuredContent"]

            general = lint_call({"text": rhythm_text})
            self.assertTrue(any("run(s) of 3+ consecutive sentences" in finding["message"] for finding in general["findings"]))
            for profile in ("methods", "social", "legal", "technical"):
                data = lint_call({"text": rhythm_text, "profile": profile})
                messages = [finding["message"] for finding in data["findings"]]
                self.assertFalse(
                    any(
                        "run(s) of 3+ consecutive sentences" in message
                        or "% of sentences sit in the 10 to 20 word band" in message
                        for message in messages
                    ),
                    (profile, messages),
                )
                self.assertTrue(any(message.startswith("Stock vocabulary:") for message in messages), profile)
            config_profile = lint_call({"text": rhythm_text, "config": {"profile": "methods"}})
            self.assertFalse(
                any("run(s) of 3+ consecutive sentences" in finding["message"] for finding in config_profile["findings"])
            )
            legal_draft = (
                "Clause 7.2: Where an invoice remains unpaid for more than 30 days after the due date, "
                "the Supplier may suspend deliveries after written notice."
            )
            legal_source = (
                "Clause 7.2: where an invoice remains unpaid for more than 30 days after the due date, "
                "the Supplier may suspend deliveries after written notice."
            )
            strict = client.request(
                "tools/call",
                {
                    "name": "humanise_patchwrite_check",
                    "arguments": {"draft": legal_draft, "sources": [legal_source]},
                },
            )["result"]["structuredContent"]
            self.assertFalse(strict["passed"])
            scoped = client.request(
                "tools/call",
                {
                    "name": "humanise_patchwrite_check",
                    "arguments": {
                        "draft": legal_draft,
                        "sources": [legal_source],
                        "level": 3,
                        "domain": "legal",
                    },
                },
            )["result"]["structuredContent"]
            self.assertFalse(scoped["passed"], scoped)
            self.assertGreaterEqual(scoped["count"], 1)
        finally:
            code, _stdout, _stderr = client.close()
        self.assertEqual(code, 0)

    def test_error_paths_and_server_survival(self):
        client = McpProcess()
        try:
            unknown = client.request("tools/call", {"name": "does_not_exist", "arguments": {}})
            self.assertEqual(unknown["error"]["code"], -32602)
            self.assertIn("Unknown tool", unknown["error"]["message"])

            invalid = client.request("tools/call", {"name": "humanise_lint", "arguments": {}})
            self.assertTrue(invalid["result"]["isError"])
            self.assertIn("text is required", invalid["result"]["content"][0]["text"])

            bad_method = client.request("notifications/nope")
            self.assertEqual(bad_method["error"]["code"], -32601)

            client.send_raw("{not valid json")
            parse_error = client.read()
            self.assertEqual(parse_error["error"]["code"], -32700)
            self.assertIsNone(parse_error["id"])

            # The server stays alive after parse and method errors.
            ping = client.request("ping")
            self.assertEqual(ping["result"], {})
        finally:
            code, _stdout, _stderr = client.close()
        self.assertEqual(code, 0)

    def test_new_public_hygiene_metadata_similarity_and_ingest_tools(self):
        import tempfile
        client = McpProcess()
        try:
            client.request("initialize", {"protocolVersion": "2025-11-25"})
            client.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
            hygiene_result = client.request(
                "tools/call",
                {"name": "humanise_hygiene", "arguments": {"text": "Invoice\u200b total is 420.", "clean": True}},
            )["result"]
            self.assertFalse(hygiene_result["isError"])
            hygiene_data = hygiene_result["structuredContent"]
            self.assertEqual(hygiene_data["findings"][0]["rule"], "unicode.zero_width")
            self.assertEqual(hygiene_data["cleaned_text"], "Invoice total is 420.")

            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "note.md"
                path.write_text("---\nauthor: Demo\n---\n\nHello.\n", encoding="utf-8")
                metadata_result = client.request(
                    "tools/call",
                    {"name": "humanise_inspect_metadata", "arguments": {"path": str(path)}},
                )["result"]
            self.assertFalse(metadata_result["isError"])
            self.assertEqual(metadata_result["structuredContent"]["kind"], "markdown")

            similarity_result = client.request(
                "tools/call",
                {
                    "name": "humanise_similarity_check",
                    "arguments": {
                        "draft": "The north depot switched its vans to quiet electric power after a trial.",
                        "sources": ["The north depot switched its vans to quiet electric power after completing a trial."],
                    },
                },
            )["result"]["structuredContent"]
            self.assertGreaterEqual(similarity_result["count"], 1)

            query_result = client.request(
                "tools/call",
                {"name": "humanise_query_pack", "arguments": {"draft": "The north depot switched its vans to quiet electric power after a trial."}},
            )["result"]["structuredContent"]
            self.assertGreaterEqual(query_result["count"], 1)

            ingest_result = client.request(
                "tools/call",
                {
                    "name": "humanise_web_ingest",
                    "arguments": {
                        "findings": [
                            {"query": "north depot vans", "url": "https://example.com/a", "classification": "verbatim_match", "snippet": "copied wording"}
                        ]
                    },
                },
            )["result"]["structuredContent"]
            self.assertEqual(ingest_result["findings"][0]["category"], "G")
        finally:
            code, _stdout, _stderr = client.close()
        self.assertEqual(code, 0)

    def test_argument_id_and_protocol_validation(self):
        client = McpProcess()
        try:
            init = client.request("initialize", {"protocolVersion": "9999-future"})
            self.assertEqual(init["result"]["protocolVersion"], "2025-11-25")
            client.send_raw('{"jsonrpc": "2.0", "id": [2], "method": "tools/list"}')
            invalid_id = client.read()
            self.assertEqual(invalid_id["error"]["code"], -32600)
            self.assertIsNone(invalid_id["id"])
            for name, arguments in (
                ("humanise_hygiene", {"text": "hello", "bogus": 1}),
                ("humanise_meaning_diff", {"before": "a", "after": "a", "bogus": 1}),
                ("humanise_format_disclosure", {"origin": "notes", "changes": "edited", "bogus": 1}),
            ):
                response = client.request("tools/call", {"name": name, "arguments": arguments})
                self.assertTrue(response["result"]["isError"], name)
                self.assertIn(f"unknown {name} argument", response["result"]["content"][0]["text"])
            ping = client.request("ping")
            self.assertEqual(ping["result"], {})
        finally:
            code, _stdout, _stderr = client.close()
        self.assertEqual(code, 0)

    def test_eof_exits_cleanly(self):
        client = McpProcess()
        code, stdout, stderr = client.close()
        self.assertEqual(code, 0)
        self.assertEqual(stdout, "")
        self.assertEqual(stderr, "")


if __name__ == "__main__":
    unittest.main()

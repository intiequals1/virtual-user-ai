"""These tests run without pip or any downloaded model."""
import importlib.util
import json
import os
import socket
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "offline_wizard", Path(__file__).resolve().parents[1] / "offline" / "install.py")
wizard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wizard)


class OfflineWizardTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.w = wizard.Workspace(Path(self.temp.name))

    def test_windows_runtime_archive_with_pinned_upstream_licence(self):
        path = Path(__file__).resolve().parents[1] / "packaging" / "build_offline.py"
        spec = importlib.util.spec_from_file_location("offline_builder", path)
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            archive = root / "win.zip"
            with wizard.zipfile.ZipFile(archive, "w") as file:
                file.writestr("llama-cli.exe", b"fixture")
                file.writestr("ggml.dll", b"fixture")
                file.writestr("unused.exe", b"fixture")
            output = root / "runtime"
            output.mkdir()
            builder.copy_runtime(archive, output, "llama-cli.exe")
            self.assertEqual({p.name for p in output.iterdir()}, {"llama-cli.exe", "ggml.dll", "LICENSE"})
            self.assertEqual(builder.digest(output / "LICENSE"),
                             "94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d")
            missing = root / "missing.zip"
            with wizard.zipfile.ZipFile(missing, "w") as file:
                file.writestr("ggml.dll", b"fixture")
            (root / "second").mkdir()
            with self.assertRaisesRegex(ValueError, "executable missing"):
                builder.copy_runtime(missing, root / "second", "llama-cli.exe")

    def test_setup_repeat_and_log(self):
        w = self.w
        for folder in (w.knowledge, w.models, w.logs, w.scratch, w.pack):
            self.assertTrue(folder.is_dir())
        self.assertEqual(w.status()["documents"], 0)
        self.assertFalse(w.status()["local_runtime_found"])
        self.assertTrue(w.status()["missing"])
        w.knowledge.joinpath("wissen.txt").write_text("Die Rechnung 450 Euro ist offen.", encoding="utf-8")
        w.chat("/set temperature 0.3")
        again = wizard.Workspace(w.base)
        self.assertEqual(again.settings["temperature"], 0.3)
        self.assertTrue(again.knowledge.joinpath("wissen.txt").is_file())
        lines = [json.loads(s) for s in w.logs.joinpath("setup.jsonl").read_text().splitlines()]
        self.assertTrue(any(line["event"] == "setup" and line["created"] for line in lines))
        self.assertEqual([line for line in lines if line["event"] == "setup"][-1]["created"], [])

    def test_grounding_abstain_and_no_network(self):
        w = self.w
        w.knowledge.joinpath("Kunden.txt").write_text("Die offene Rechnung beträgt 450 Euro.", encoding="utf-8")
        with patch.object(socket, "create_connection", side_effect=AssertionError("network")), \
             patch.object(socket, "getaddrinfo", side_effect=AssertionError("DNS")):
            answer = w.chat("Welche Rechnung?")
            self.assertEqual(answer["mode"], "extract")
            self.assertEqual(answer["sources"][0]["file"], "Kunden.txt")
            self.assertIn("450 Euro", answer["sources"][0]["excerpt"])
            self.assertFalse(w.chat("Astronomie?")["sources"])
            w.chat("/set mode local")
            self.assertEqual(w.chat("Rechnung")["mode"], "not_ready")
            with self.assertRaises(ValueError):
                w.chat("/set temperature 7")
            with self.assertRaises(ValueError):
                w.chat("/set model ../x.gguf")
        self.assertEqual(json.loads(w.config.read_text())["mode"], "local")
        log = (w.logs / "setup.jsonl").read_text()
        self.assertNotIn("Rechnung", log)
        self.assertNotIn("450 Euro", log)

    def test_cli_contract_no_external_request(self):
        w = self.w
        w.knowledge.joinpath("Beleg.txt").write_text("Vertrag: Musterbetrag 450 Euro.", encoding="utf-8")
        model = w.models / "test.gguf"
        model.write_bytes(b"GGUFsynthetic")
        fake = w.pack / wizard.platform_key() / "llama" / ("llama-cli.exe" if os.name == "nt" else "llama-cli")
        fake.write_text("test-only", encoding="utf-8")
        fake.chmod(0o700)
        w.chat("/set model test.gguf")
        w.chat("/set mode local")
        calls = []
        def simulated_cli(cmd, **kwargs):
            calls.append(cmd)
            self.assertFalse(kwargs["shell"])
            self.assertIn("--offline", cmd)
            self.assertIn("--single-turn", cmd)
            self.assertEqual(kwargs["env"]["HF_HUB_OFFLINE"], "1")
            self.assertEqual(cmd[cmd.index("-m") + 1], str(model))
            self.assertNotIn("https://", " ".join(cmd))
            prompt = Path(cmd[cmd.index("-f") + 1]).read_text(encoding="utf-8")
            self.assertIn("Musterbetrag 450 Euro", prompt)
            self.assertNotIn("Musterbetrag", " ".join(cmd))
            return wizard.subprocess.CompletedProcess(cmd, 0, "450 Euro [Q1]", "")
        with patch.object(wizard.subprocess, "run", side_effect=simulated_cli):
            answer = w.chat("Musterbetrag?")
        self.assertEqual(answer["mode"], "local")
        self.assertEqual(answer["answer"], "450 Euro [Q1]")
        self.assertEqual(len(calls), 1)
        self.assertFalse(list(w.scratch.glob("*.txt")))

    def test_http_session_and_chat(self):
        w = self.w
        w.knowledge.joinpath("test.txt").write_text("Rechnung 450 Euro", encoding="utf-8")
        server, url = wizard.make_server(w)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(lambda: server.shutdown() if thread.is_alive() else None)
        base, token = url.split("/?session=")
        client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with client.open(url) as response:
            html = response.read().decode()
            self.assertIn("Offline-Wizard", html)
            self.assertIn('id="nutzungsrechte"', html)
            self.assertIn("§ 42 UrhG", html)
            self.assertIn("§ 42h Abs. 6 UrhG", html)
            self.assertIn("Keinen Kopierschutz umgehen", html)
            self.assertIn('href="#nutzungsrechte"', html)
            self.assertIn('aria-describedby="chat-rights"', html)
            self.assertLess(html.index('id="nutzungsrechte"'), html.index("Lege Dokumente"))
            self.assertNotRegex(html, r'(?:href|src)="https?://')
            self.assertIn(token, html)
        with client.open(base + "/") as response:
            self.assertNotIn(token, response.read().decode())
        with self.assertRaises(urllib.error.HTTPError) as err:
            client.open(base + "/api/status")
        self.assertEqual(err.exception.code, 404)
        def post(path, payload, supplied=token, origin=base):
            req = urllib.request.Request(base + path, json.dumps(payload).encode(),
                        {"Content-Type": "application/json", "X-Session-Token": supplied,
                         "Origin": origin})
            with client.open(req) as response:
                return json.loads(response.read())
        with self.assertRaises(urllib.error.HTTPError) as err:
            post("/api/chat", {"message": "Rechnung"}, supplied="wrong")
        self.assertEqual(err.exception.code, 403)
        with self.assertRaises(urllib.error.HTTPError) as err:
            post("/api/chat", {"message": "Rechnung"}, origin="https://example.invalid")
        self.assertEqual(err.exception.code, 403)
        self.assertEqual(post("/api/chat", {"message": "Rechnung"})["sources"][0]["excerpt"], "Rechnung 450 Euro")
        self.assertTrue(post("/api/stop", {})["stopped"])
        thread.join(timeout=3)
        self.assertFalse(thread.is_alive())

    def test_near_match_named_object_abstains(self):
        w = self.w
        (w.knowledge / "vega.txt").write_text("Projekt Vega hat die Freigabe offen.", encoding="utf-8")
        w.chat("/set mode local")
        with patch.object(wizard.subprocess, "run", side_effect=AssertionError("must not invoke")):
            a = w.chat("Was ist der Status für Projekt Orion?")
        self.assertEqual(a["mode"], "insufficient")
        self.assertIn("Projekt Orion", a["answer"])
        self.assertNotIn("Freigabe", a["answer"])
        self.assertTrue(a["sources"])  # related, not answer evidence
        self.assertNotEqual(w.chat("Projekt Vega?")["mode"], "insufficient")

    def test_native_cli_transcript_and_incomplete_thought(self):
        prompt = '{"question":"Testfrage","references":[]}'
        raw = ("Loading model...\nbuild      : b9717\navailable commands:\n\n> " + prompt
               + "\n\n[Start thinking]\nnot an answer\n[End thinking]\n\n450 Euro [Q1]\n\n[ Prompt: 1.0 t/s | Generation: 1.0 t/s ]\n\nExiting...\n")
        self.assertEqual(wizard.clean_cli_answer(raw, prompt), "450 Euro [Q1]")
        with self.assertRaises(RuntimeError):
            wizard.clean_cli_answer(raw.replace("[End thinking]", ""), prompt)
        with self.assertRaises(RuntimeError):
            wizard.clean_cli_answer(raw.replace("Exiting...", ""), prompt)
        with self.assertRaises(RuntimeError):
            wizard.clean_cli_answer(prompt, prompt)

    def test_bundled_pack_integrity_and_tamper(self):
        w = self.w
        cli = w.pack / wizard.platform_key() / "llama" / ("llama-cli.exe" if os.name == "nt" else "llama-cli")
        cli.write_bytes(b"mock runtime"); cli.chmod(0o700)
        model = w.pack / "models" / wizard.BUNDLE_MODEL
        model.write_bytes(b"GGUF mock")
        files = [{"path":p.relative_to(w.pack).as_posix(), "size":p.stat().st_size,
                  "sha256":wizard.hashlib.sha256(p.read_bytes()).hexdigest()} for p in (cli,model)]
        (w.pack / "bundle-manifest.json").write_text(json.dumps({"platform":wizard.platform_key(),
                     "model":wizard.BUNDLE_MODEL,"files":files}),encoding="utf-8")
        self.assertTrue(wizard.verify_bundled_pack(w.pack))
        # The existing settings are preserved. A pristine first start uses the verified preset.
        w.config.unlink()
        first = wizard.Workspace(w.base)
        self.assertEqual(first.settings["model"], wizard.BUNDLE_MODEL)
        self.assertEqual(first.settings["mode"], "local")
        cli.write_bytes(b"tamper")
        damaged = wizard.Workspace(w.base)
        self.assertFalse(damaged.bundle_verified)
        self.assertIsNone(damaged.cli())
        self.assertTrue(damaged.status()["missing"])

    def test_docx_and_html_no_script(self):
        w = self.w
        with wizard.zipfile.ZipFile(w.knowledge / "note.docx", "w") as archive:
            archive.writestr("word/document.xml", '<w:document xmlns:w="urn:test"><w:t>Kontrollsatz 55</w:t></w:document>')
        (w.knowledge / "note.html").write_text("<p>Kontrollsatz 77</p><script>hidden secret</script>", encoding="utf-8")
        refs = w.chat("Kontrollsatz")["sources"]
        self.assertEqual({r["file"] for r in refs}, {"note.docx", "note.html"})
        self.assertFalse(w.chat("hidden secret")["sources"])

if __name__ == "__main__":
    unittest.main()

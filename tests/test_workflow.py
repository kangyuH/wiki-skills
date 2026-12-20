"""Test the public workflows using only temporary, synthetic records."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
GATE = SKILLS / "wiki-editor" / "scripts" / "review_gate.py"
PROGRESS = SKILLS / "project-wiki" / "scripts" / "check_progress.py"


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        self.log = self.work / "review.json"
        self.packet = self.draft(1)
        self.reviewer = "reader"

    def draft(self, number):
        file = self.work / f"article {number}.md"
        file.write_text(f"第 {number} 稿\n", encoding="utf-8")
        return file

    def invoke(self, script, *args, reject=False):
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(script), *map(str, args)],
            encoding="utf-8", capture_output=True, cwd=self.work,
        )
        if reject:
            self.assertEqual(result.returncode, 1, result)
            self.assertNotIn("Traceback", result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def gate(self, action, *args, **kwargs):
        return self.invoke(GATE, action, self.log, self.packet, *args, **kwargs)

    def begin(self):
        return self.gate("start", self.reviewer).split()[1]

    def verdict(self, ticket, result, *opts, **kwargs):
        return self.gate(
            "record", self.reviewer, f"WIKI {ticket} {result}", *opts, **kwargs
        )

    def test_draft_is_bound_to_approval(self):
        ticket = self.begin()
        self.gate("check", reject=True)
        self.assertEqual(self.verdict(ticket, "PASS", "--agree"), "READY")
        self.assertEqual(self.gate("check"), f"READY {ticket}")
        self.packet.write_text("A different draft", encoding="utf-8")
        self.gate("check", reject=True)
        self.assertTrue(self.gate("next", self.reviewer).startswith("WAIT R1-"))

    def test_only_disagreements_count(self):
        ticket = self.begin()
        previous = self.log.read_bytes()
        for phase in ["SCOPE", "READ", "INVALID"]:
            self.verdict(ticket, phase, reject=True)
        self.verdict(ticket, "REVISE", "--agree", reject=True)
        self.assertEqual(self.log.read_bytes(), previous)
        self.assertEqual(self.verdict(ticket, "REVISE"), "REVISE")
        self.packet = self.draft(2)
        second = self.gate("next", self.reviewer).split()[1]
        self.assertTrue(second.startswith("R2-"))
        self.assertEqual(self.verdict(second, "PASS"), "REVISE")
        self.packet = self.draft(3)
        third = self.gate("next", self.reviewer).split()[1]
        self.assertTrue(third.startswith("R3-"))
        self.assertEqual(self.verdict(third, "PASS", "--agree"), "READY")
        self.assertIn("disagreements=2/3", self.invoke(GATE, "status", self.log))

    def test_stopped_cycle_requires_new_feedback_and_preserves_history(self):
        ticket = self.begin()
        for number in (1, 2, 3):
            if number > 1:
                self.packet = self.draft(number)
                ticket = self.gate("next", self.reviewer).split()[1]
            state = self.verdict(ticket, "REVISE")
        self.assertEqual(state, "STOP")
        old = json.loads(self.log.read_text(encoding="utf-8"))
        self.packet = self.draft(4)
        self.gate("next", self.reviewer, reject=True)
        self.gate("feedback", "fresh", "--after", old[0]["ticket"],
                  "--ref", "request-A", reject=True)
        fourth = self.gate("feedback", "fresh", "--after", ticket,
                           "--ref", "request-A").split()[1]
        self.assertTrue(fourth.startswith("R1-"))
        self.reviewer = "fresh"
        self.assertEqual(self.verdict(fourth, "PASS", "--agree"), "READY")
        self.assertEqual(json.loads(self.log.read_text(encoding="utf-8"))[:3], old)
        self.packet = self.draft(5)
        self.gate("feedback", "another", "--after", fourth,
                  "--ref", "request-A", reject=True)

    def test_replacement_rejects_late_receipt(self):
        first = self.begin()
        second = self.gate("replace", first, "replacement").split()[1]
        self.gate("replace", second, "other", reject=True)
        self.verdict(first, "PASS", "--agree", reject=True)
        self.verdict(second, "PASS", "--agree", reject=True)
        self.reviewer = "replacement"
        self.assertEqual(self.verdict(second, "PASS", "--agree"), "READY")

    def test_human_confirmation_is_separate(self):
        path = self.work / "progress.json"
        state = {"scope": "Map A", "plan": {"version": "S1", "draft": "proposal"}}

        def check(expected):
            path.write_text(json.dumps(state), encoding="utf-8")
            before = path.read_bytes()
            self.assertTrue(self.invoke(PROGRESS, path).startswith(expected))
            self.assertEqual(path.read_bytes(), before)

        def receipt(version, ref):
            return dict(decision="CONFIRMED", version=version,
                        ref=ref, scope=state["scope"], by="user")

        check("WAIT_USER plan")
        state["plan"]["human"] = receipt("S1", "scope-approval")
        check("PREPARE keywords")
        versions = ["S1"]
        for stage, version in [("keywords", "K1"), ("tree", "T1"), ("wiki", "W1")]:
            state[stage] = dict(version=version, draft=f"{stage}-draft", base=versions[:])
            if stage == "wiki":
                check("CHECK_AI wiki")
                state[stage]["ai"] = dict(decision="READY", version=version,
                                          scope=state["scope"], round=1, cycle=1,
                                          disagreements=0, ref="independent-review")
            check("WAIT_HUMAN " + stage)
            state[stage]["human"] = receipt(version, stage + "-approval")
            versions.append(version)
        check("CONTENT_ONLY")
        state["wiki"]["human"]["ref"] = "independent-review"
        check("WAIT_HUMAN wiki")
        state["tree"]["base"] = ["S1", "K0"]
        check("RECHECK tree")

    def test_sibling_links_resolve_after_install(self):
        for source in SKILLS.rglob("*.md"):
            for ref in re.findall(r"\]\(([^)]+)\)", source.read_text(encoding="utf-8")):
                if ref.startswith("https://"):
                    continue
                dest = (source.parent / ref).resolve()
                self.assertIn(SKILLS.resolve(), dest.parents, ref)
                self.assertTrue(dest.is_file(), ref)


if __name__ == "__main__":
    unittest.main()

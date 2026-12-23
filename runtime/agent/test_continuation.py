import unittest
from continuation import Turn


class Check(unittest.TestCase):
    def report(self, text):
        t = Turn()
        for j in [
            {"type": "thread.started", "thread_id": "a" * 36},
            {
                "type": "item.completed",
                "item": {"type": "command_execution", "exit_code": 0},
            },
            {"type": "item.completed", "item": {"type": "agent_message", "text": text}},
            {"type": "turn.completed"},
        ]:
            t.see(j)
        return t

    def test_report(self):
        self.assertTrue(
            self.report("The rocket has not launched. Expanded iron production.").more()
        )

    def test_stop(self):
        for s in [
            "STOP_RUN",
            "Launch verified",
            "operator stop",
            "quota exhausted",
            "",
        ]:
            self.assertFalse(self.report(s).more())

    def test_session(self):
        t = self.report("Still working.")
        t.see({"type": "thread.started", "thread_id": "b" * 36})
        self.assertFalse(t.more())

    def test_failure(self):
        t = self.report("Still working.")
        t.see({"type": "turn.failed"})
        self.assertFalse(t.more())


if __name__ == "__main__":
    unittest.main()

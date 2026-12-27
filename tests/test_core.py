import unittest

from jixia.core import ContentRecord, RuleGate, Ledger, publish, PUBLISHED, REJECTED


def make_record(**kw):
    defaults = dict(title="hello", body="a decent body", author="agent-1", tags=["demo"])
    defaults.update(kw)
    return ContentRecord(**defaults)


class TestRuleGate(unittest.TestCase):
    def test_pass(self):
        verdict = RuleGate().adjudicate(make_record())
        self.assertTrue(verdict.approved)

    def test_empty_title_rejected(self):
        verdict = RuleGate().adjudicate(make_record(title="  "))
        self.assertFalse(verdict.approved)

    def test_banned_word(self):
        gate = RuleGate(banned_words=["spam"])
        self.assertFalse(gate.adjudicate(make_record(body="this is spam")).approved)

    def test_required_tag(self):
        gate = RuleGate(required_tags=["news"])
        self.assertFalse(gate.adjudicate(make_record()).approved)
        self.assertTrue(gate.adjudicate(make_record(tags=["news"])).approved)


class TestLedger(unittest.TestCase):
    def test_chain_verifies(self):
        ledger = Ledger()
        ledger.append(make_record())
        ledger.append(make_record(title="second"))
        self.assertTrue(ledger.verify())

    def test_tamper_detected(self):
        ledger = Ledger()
        ledger.append(make_record())
        ledger.append(make_record(title="second"))
        ledger.entries[0]["title"] = "tampered"
        self.assertFalse(ledger.verify())


class TestPublish(unittest.TestCase):
    def test_approved_goes_to_ledger(self):
        ledger = Ledger()
        record = make_record()
        verdict = publish(record, RuleGate(), ledger)
        self.assertTrue(verdict.approved)
        self.assertEqual(record.status, PUBLISHED)
        self.assertEqual(len(ledger.entries), 1)

    def test_rejected_stays_out(self):
        ledger = Ledger()
        record = make_record(body="")
        verdict = publish(record, RuleGate(), ledger)
        self.assertFalse(verdict.approved)
        self.assertEqual(record.status, REJECTED)
        self.assertEqual(len(ledger.entries), 0)


if __name__ == "__main__":
    unittest.main()

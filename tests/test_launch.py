"""Regression tests for the desktop demo and credential-free mock of the IBM check."""
import contextlib
import io
import os
from unittest import TestCase
from unittest.mock import patch

from app.answers import answer
from app.ledger import snapshot
from app.intents import EXAMPLES, LABELS
import check_ibm


@patch.dict(os.environ, {"REBATE_MODE": "local"})
class DemoTests(TestCase):
    def test_six_customer_prompts(self):
        for question, expected, detail in [
                ("What is my settlement status?", "settlement", "CN-0921"),
                ("What is my current rebate?", "balance", "₹11,400"),
                ("How much more should I purchase to reach Gold?", "next_tier", "₹1,20,000"),
                ("What if I spend ₹50,000?", "simulate", "₹12,900"),
                ("Have my refunds been deducted?", "ledger", "₹20,000"),
                ("Can I download my achievement statement?", "statement", "Atlas Traders")]:
            with self.subTest(question=question):
                reply = answer(snapshot("atlas"), question)
                self.assertEqual(reply["intent"], expected)
                self.assertIn(detail, reply["message"])

    def test_actions_and_examples_agree(self):
        self.assertEqual(set(check_ibm.CASES), LABELS)
        self.assertTrue(all(len(x)==2 for x in EXAMPLES))
        self.assertEqual(len({q.casefold() for q, _ in EXAMPLES}), len(EXAMPLES))

    @patch("check_ibm.watson", return_value="help")
    def test_no_fallback_during_cloud_check(self, mock):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(check_ibm.check_actions())
        self.assertEqual(mock.call_count, 7)

    @patch("check_ibm.runpy.run_module")
    @patch("check_ibm.watson", side_effect=list(check_ibm.CASES))
    @patch("check_ibm.getpass.getpass", return_value="demo-only-placeholder")
    @patch("builtins.input", side_effect=["service","aid","eid"])
    def test_start_only_after_all_seven_pass(self, prompt, secret, mock, run):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.assertTrue(check_ibm.guided_start())
        self.assertEqual(mock.call_count, 7)
        run.assert_called_once_with("launch", run_name="__main__")
        self.assertNotIn("demo-only-placeholder", stream.getvalue())
        self.assertNotIn("WATSON_APIKEY", os.environ)

    @patch("check_ibm.runpy.run_module")
    @patch("check_ibm.watson", side_effect=ValueError("invalid URL"))
    @patch("check_ibm.getpass.getpass", return_value="demo-only-placeholder")
    @patch("builtins.input", side_effect=["service","aid","eid"])
    def test_bad_settings_do_not_start_server(self, prompt, secret, mock, run):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(check_ibm.guided_start())
        run.assert_not_called()
        self.assertNotIn("WATSON_APIKEY", os.environ)

    @patch("app.intents.httpx.post")
    @patch.dict(os.environ, {"REBATE_MODE":"ibm","WATSON_APIKEY":"test-only",
        "WATSON_URL":"https://api.us-south.assistant.watson.cloud.ibm.com/instances/test",
        "WATSON_ASSISTANT_ID":"aid","WATSON_ENVIRONMENT_ID":"eid"})
    def test_conflicting_cloud_labels_fall_back(self, post):
        post.return_value.json.return_value = {"output":{"generic":[
            {"response_type":"text","text":val} for val in ("statement","simulate")]}}
        result = answer(snapshot("atlas"), "What is my current rebate?")
        self.assertIn("fallback",result["engine"])
        self.assertEqual(result["intent"],"balance")

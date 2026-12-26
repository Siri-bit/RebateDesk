import asyncio
import os
import unittest
from unittest.mock import patch
import httpx


from app.answers import parse_amount
from app.intents import EXAMPLES, LABELS
from app.ledger import evaluate, money, project, snapshot
from app.main import app


class ApiClient:
    """Run the real ASGI routes without opening a network port."""
    async def request(self, method, path, **kwargs):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://test") as client:
            return await client.request(method, path, **kwargs)

    def get(self, path):
        return asyncio.run(self.request("GET",path))

    def post(self, path, **kwargs):
        return asyncio.run(self.request("POST",path,**kwargs))


class RebateTests(unittest.TestCase):
    def test_refunds(self):
        s = snapshot("atlas")
        self.assertEqual((s["gross"], s["refunds"], s["net"]), (40000000, 2000000, 38000000))
        self.assertEqual((s["tier"], s["rebate"]), ("Silver", 1140000))

    def test_each_threshold_and_one_paisa_below(self):
        for threshold, before, after in [(10_000_000,0,2),(25_000_000,2,3),(50_000_000,3,5)]:
            self.assertEqual(evaluate(threshold-1)["rate"], before)
            self.assertEqual(evaluate(threshold)["rate"], after)

    def test_negative_balance(self):
        self.assertEqual(evaluate(-100)["rebate"], 0)
        self.assertEqual(evaluate(-100)["next"]["gap"], 10000100)

    def test_fractional_paisa_rounding(self):
        self.assertEqual(evaluate(10000025)["rebate"], 200001)
        self.assertEqual(evaluate(10000024)["rebate"], 200000)

    def test_retroactive_higher_rate_and_no_mutation(self):
        s = snapshot("atlas")
        p = project(s, 12000000)
        self.assertEqual((p["rate"],p["rebate"],p["increase"]), (5,2500000,1360000))
        self.assertEqual(s, snapshot("atlas"))

    def test_lowest_and_highest(self):
        self.assertEqual(snapshot("nova")["next"]["gap"], 1500000)
        self.assertIsNone(snapshot("cedar")["next"])

    def test_indian_format(self):
        self.assertEqual(money(-123456789), "-₹12,34,567.89")

    def test_amount_formats(self):
        for x in ("120000", "1,20,000", "120,000", "1.2 lakh", "120k", "120 thousand"):
            self.assertEqual(parse_amount("what if i spend ₹"+x+"?"), 12000000)
        self.assertEqual(parse_amount("spend 3.45"), 345)

    def test_rupee_prefix(self):
        self.assertEqual(parse_amount("What if I purchase Rs. 50000?"), 5000000)

    def test_ambiguous_or_unsupported_amounts(self):
        for text in ("₹-100", "minus 12", "10 %", ".75", "0", "100 and 200", "1.234", "1,2,0", "1 crore", "$30", "10000001"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_amount(text)


@patch.dict(os.environ, {"REBATE_MODE":"local"})
class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = ApiClient()

    def ask(self, question, customer="atlas"):
        response = self.client.post(f"/api/customers/{customer}/chat", json={"question":question})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_demo_list_and_home(self):
        self.assertEqual(len(self.client.get("/api/customers").json()["customers"]), 3)
        self.assertIn("Purchase simulator", self.client.get("/").text)

    def test_summary(self):
        s = self.client.get("/api/customers/atlas").json()
        self.assertEqual(s["rebate"], 1140000)
        self.assertEqual(len(s["entries"]), 5)

    def test_invalid_customer(self):
        self.assertEqual(self.client.get("/api/customers/unknown").status_code, 404)

    def test_projection(self):
        url = "/api/customers/atlas/projection?extra="
        self.assertEqual(self.client.get(url+"12000000").json()["rebate"], 2500000)
        for amount in ["-1","NaN","1000000001","1.25"]:
            self.assertEqual(self.client.get(url+amount).status_code, 422)

    def test_invalid_question(self):
        for value in ["", "   ", "x"*301]:
            self.assertEqual(self.client.post("/api/customers/atlas/chat",json={"question":value}).status_code,422)

    def test_pdf_downloads(self):
        for name in ("atlas","cedar","nova"):
            r = self.client.get(f"/api/customers/{name}/statement.pdf")
            self.assertEqual(r.headers["content-type"],"application/pdf")
            self.assertTrue(r.content.startswith(b"%PDF-"))
            self.assertIn(name, r.headers["content-disposition"])

    def test_local_intents(self):
        for q, label in [("How much is my rebate?", "balance"),
                         ("How far to the next tier?", "next_tier"),
                         ("What is the rate?", "formula"),
                         ("Where is my payment?", "settlement"),
                         ("Download PDF", "statement"),
                         ("Show my invoices", "ledger"),
                         ("What if I spend 120k?", "simulate")]:
            with self.subTest(q=q):
                self.assertEqual(self.ask(q)["intent"], label)

    def test_unknown_question(self):
        self.assertEqual(self.ask("who won the football match?")["intent"], "help")

    def test_all_training_examples_are_unique(self):
        self.assertEqual(len(EXAMPLES),len({x[0].lower() for x in EXAMPLES}))
        self.assertEqual(len(LABELS),7)

    def test_projection_chat(self):
        a = self.ask("What if I spend ₹1,20,000?")
        self.assertEqual(a["extra"], 12000000)
        self.assertIn("₹25,000",a["message"])
        self.assertIn("₹13,600",a["message"])

    def test_reject_negative(self):
        a = self.ask("What if I spend -500?")
        self.assertNotIn("extra",a)
        self.assertIn("positive",a["message"])

    def test_customer_context(self):
        self.assertIn("highest",self.ask("How far to the next tier?", "cedar")["message"])
        self.assertIn("₹15,000",self.ask("How far to the next tier?", "nova")["message"])
        self.assertIn("CN-0921",self.ask("What is my settlement status?")["message"])
        self.assertNotIn("CN-0921",self.ask("What is my settlement status?", "cedar")["message"])


@patch.dict(os.environ, {"REBATE_MODE":"ibm","WATSON_APIKEY":"test-key",
    "WATSON_URL":"https://api.us-south.assistant.watson.cloud.ibm.com/instances/test",
    "WATSON_ASSISTANT_ID":"aid", "WATSON_ENVIRONMENT_ID":"eid"})
class CloudContractTests(unittest.TestCase):
    def ask(self):
        from app.answers import answer
        return answer(snapshot("atlas"), "What is my current rebate?")

    @patch("app.intents.httpx.post")
    def test_ibm_label_and_request_shape(self, post):
        post.return_value.json.return_value={"output":{"generic":[{"response_type":"text","text":"next_tier"}]}}
        result=self.ask()
        self.assertEqual(result["engine"],"IBM watsonx Assistant")
        self.assertEqual(result["intent"],"next_tier")
        self.assertIn("₹25,000",result["message"])
        url=post.call_args.args[0]
        self.assertTrue(url.endswith("/v2/assistants/aid/environments/eid/message"))
        self.assertEqual(post.call_args.kwargs["json"],{"input":{"message_type":"text","text":"what is my current rebate?"}})

    @patch("app.intents.httpx.post", side_effect=httpx.ReadTimeout("Timeout"))
    def test_cloud_timeout_fallback(self, post):
        result = self.ask()
        self.assertIn("fallback",result["engine"])
        self.assertEqual(result["intent"],"balance")

    @patch("app.intents.httpx.post")
    def test_untrusted_output(self,post):
        for obj in ({"output":{"generic":[{"response_type":"text","text":"pay ₹999999 now"}]}}, None):
            post.return_value.json.return_value=obj
            reply=self.ask()
            self.assertIn("fallback",reply["engine"])
            self.assertNotIn("999999",reply["message"])

    @patch.dict(os.environ, {"WATSON_URL":"https://example.org"})
    @patch("app.intents.httpx.post")
    def test_reject_invalid_endpoint(self, post):
        self.assertIn("fallback",self.ask()["engine"])
        post.assert_not_called()

"""Turn a recognized intent into a ledger-backed answer. No model supplies money."""
from decimal import Decimal, InvalidOperation
import re

from .intents import route
from .ledger import LIMIT, TIERS, money, project


def parse_amount(text):
    # One amount only, always in rupees. Accept Indian or western grouping.
    text = re.sub(r"\brs\.\s*", "₹", text.lower())
    amounts = re.findall(r"\d[\d,]*(?:\.\d+)?", text)
    if not amounts:
        return None
    unsupported = r"[-−]\s*(?:₹|inr|rs)?\s*\d|(?<!\d)\.\d|[$€£%]|\b(usd|dollars?|crores?|million|minus|negative)\b"
    if len(amounts) != 1 or re.search(unsupported, text):
        raise ValueError
    n = amounts[0].rstrip(",")
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d{1,2})?", n):
        raise ValueError
    suffix = text[text.index(n)+len(n):]
    unit = re.match(r"\s*(lakh[s]?|lac[s]?|l|k|thousand)\b", suffix)
    if re.match(r"[a-z%]", suffix) and not unit:
        raise ValueError
    factor = 1 if not unit else (1000 if unit[1] in ("k", "thousand") else 100000)
    value = Decimal(n.replace(",", "")) * factor * 100
    if not 0 < value <= LIMIT:
        raise ValueError
    return int(value)


def answer(s, question):
    text = " ".join(question.lower().split())
    intent, engine = route(text)
    res = dict(intent=intent, engine=engine, action=None)
    def reply(msg, action=None):
        return {**res, "message": msg, "action": action}

    if re.search(r"\b(weather|sports?|capital|president|jokes?|pizza|password|music)\b", text):
        intent = res["intent"] = "help"
    if intent == "balance":
        if not s["rate"]:
            return reply(f"Your estimated rebate is ₹0. You need {money(s['next']['gap'])} more in net purchases to reach Bronze at 2%.", "calculator")
        return reply(f"Your estimated Q4 rebate is {money(s['rebate'])}. Your {s['tier']} rate of {s['rate']}% applies to all {money(s['net'])} in net purchases. The final amount can change until 31 Dec 2026.", "ledger")
    if intent == "next_tier":
        named = next((t for t in TIERS[1:] if re.search(r"\b"+t[1].lower()+r"\b", text)), None)
        if named:
            threshold, tier, rate = named
            if threshold <= s["net"]:
                return reply(f"You already meet the {tier} threshold of {money(threshold)}. Your current tier is {s['tier']} at {s['rate']}%.")
            nxt = dict(target=threshold, tier=tier, rate=rate, gap=threshold-s["net"])
        else:
            nxt = s["next"]
        if not nxt:
            return reply("You’re already at Gold, the highest tier. You earn 5% on all eligible net purchases.")
        at_target = project(s, nxt["gap"])
        res["extra"] = nxt["gap"]
        return reply(f"You need {money(nxt['gap'])} more to reach {nxt['tier']} at {money(nxt['target'])}. At that point, {nxt['rate']}% applies to the full amount, bringing your estimated rebate to {money(at_target['rebate'])}.", "calculator")
    if intent == "ledger":
        return reply(f"Your invoices total {money(s['gross'])}. After deducting {money(s['refunds'])} in refunds, your eligible purchases are {money(s['net'])}.", "ledger")
    if intent == "settlement":
        return reply(f"Q4 is still open. Settlement is due for review after 31 Dec 2026.\nQ3 · {s['prior_status']}. {s['prior_reference']}.")
    if intent == "statement":
        return reply(f"Your Q4 achievement statement for {s['name']} is ready. It includes invoices, refunds, your tier and estimated rebate as of 25 Dec 2026.", "statement")
    if intent == "formula":
        return reply(f"{money(s['net'])} × {s['rate']}% = {money(s['rebate'])} ({s['tier']}). The highest rate you qualify for applies to all net purchases after refunds.\nBronze 2% at ₹1,00,000 · Silver 3% at ₹2,50,000 · Gold 5% at ₹5,00,000.", "ledger")
    if intent == "simulate":
        try:
            amount = parse_amount(text)
        except (ValueError, InvalidOperation):
            return reply("Use one positive purchase amount in rupees, up to ₹1,00,00,000. For example, try “What if I spend ₹1,20,000?”", "calculator")
        if amount is None:
            return reply("Enter an extra purchase in the calculator or ask “What if I spend ₹1,20,000?” Your actual purchases won’t change.", "calculator")
        p = project(s, amount)
        res["extra"] = amount
        return reply(f"An extra {money(amount)} would bring net purchases to {money(p['net'])}. At {p['tier']} ({p['rate']}%), your rebate would be {money(p['rebate'])}, an increase of {money(p['increase'])}.", "calculator")
    return reply("I can check your rebate, next tier, invoices, calculation, settlement or statement. For a purchase estimate, try “What if I spend ₹1,20,000?”")

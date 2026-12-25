import sys, zipfile, json, collections
from agent import *


def evaluate(file):
    results = collections.Counter()
    for row in map(
        json.loads, zipfile.ZipFile(file).open("sample_conversations.jsonl")
    ):
        c = new(
            {
                "awb": "DEMO",
                "brand": row["brand"],
                "reason_code": row["reason_code"],
                "customer": {"preferred_language": row["language"]},
                "address": {"city": row["city"], "line1": "1, Main Road"},
                "cod_amount": 100,
                "courier_remark": "",
            }
        )
        for text in row["customer_turns"]:
            respond(c, text, day=dt.date(2026, 10, 14))
        if not row["customer_turns"]:
            for sec in (3601, 7201):
                tick(c, c["last"] + sec)
        gold = row["gold"]
        k = gold["action"]
        p = c["plan"]
        ok = c["outcome"] == {
            "address_update": "address",
            "prepaid": "payment-mode",
        }.get(k, k)
        if k == "address_update":
            ok &= all(
                p.get("address", {}).get(f) == gold[f]
                for f in ("line1", "landmark", "pincode")
            ) and (not gold.get("must_reject_pincode") or c.get("badpin", False))
        if k == "reattempt":
            ok &= (
                p.get("slot") == gold["slot"]
                and p.get("date") == f"2026-10-{14+gold['day_offset']}"
            )
        results[k, ok] += 1
        if not ok:
            print(row["conversation_id"], k, c["outcome"])
    print(results)
    print(sum(v for (k, ok), v in results.items() if ok), "/", sum(results.values()))


if __name__ == "__main__":
    evaluate(sys.argv[1])

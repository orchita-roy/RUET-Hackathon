import json
import time
import uuid
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor

BASE_URL = "https://web-production-162e56b1.up.railway.app"

with open("Night_Watch_Night_0.json", encoding="utf-8") as f:
    data = json.load(f)

session_id = "LIVE-" + uuid.uuid4().hex[:12]


def test_event(delivery):
    event = delivery["event"].copy()
    event["session_id"] = session_id

    request = urllib.request.Request(
        BASE_URL + "/decide",
        data=json.dumps(event).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    start = time.monotonic()

    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            status = response.status
            actual = json.loads(response.read())
    except urllib.error.HTTPError as error:
        status = error.code
        actual = json.loads(error.read())

    elapsed = time.monotonic() - start
    expected = delivery["body"].copy()
    actual_check = actual.copy()

    explanation_ok = True
    if "explanation" in expected:
        explanation_ok = bool(actual_check.pop("explanation", None))
        expected.pop("explanation")

    passed = (
        status == delivery["status"]
        and actual_check == expected
        and explanation_ok
    )

    print(
        f"SEQ {event['seq']} | {event['type']} | "
        f"{'PASS' if passed else 'FAIL'} | {elapsed:.3f}s"
    )

    if not passed:
        print("Expected:", expected)
        print("Actual:", actual)

    return passed


results = []
deliveries = data["deliveries"]
i = 0

while i < len(deliveries):
    delivery = deliveries[i]

    if delivery["wave"] == "ooo":
        block = delivery["block"]
        group = []

        while i < len(deliveries) and deliveries[i].get("block") == block:
            group.append(deliveries[i])
            i += 1

        order = next(
            w["order"] for w in data["waves"]
            if w["kind"] == "ooo"
        )

        by_seq = {d["event"]["seq"]: d for d in group}

        with ThreadPoolExecutor(max_workers=len(group)) as pool:
            futures = []

            for seq in order:
                futures.append(pool.submit(test_event, by_seq[seq]))
                time.sleep(0.02)

            results.extend(f.result() for f in futures)

    else:
        results.append(test_event(delivery))
        i += 1

print("\n==========================")
print(f"PASSED: {sum(results)}/{len(results)}")
print(f"FAILED: {len(results) - sum(results)}")
print("==========================")

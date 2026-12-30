import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path("/var/lib/agro-impact")
EXPLORER = "https://agroland.theagrostore.com/tx/"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def stamp_context(folio, root=ROOT):
    key = hashlib.sha256(folio.encode("utf-8")).hexdigest() + ".json"
    publication = read_json(root / "publications" / key)
    if (
        publication.get("folio") != folio
        or publication.get("status") != "published"
        or (root / "archived" / key).exists()
    ):
        raise ValueError("Folio is not an active published report")

    matches = []
    for path in (root / "reports").glob("*.json"):
        raw = path.read_bytes()
        try:
            candidate = json.loads(raw)
        except ValueError:
            continue
        if isinstance(candidate, dict) and candidate.get("event_id") == folio:
            matches.append((raw, candidate))

    if len(matches) != 1:
        raise ValueError("Expected exactly one report for this folio")

    raw, report = matches[0]
    report_hash = hashlib.sha256(raw).hexdigest()
    if report_hash != publication.get("original_report_sha256"):
        raise ValueError("Report does not match the published evidence hash")

    content = report.get("content") or {}
    results = report.get("cleanup_results") or content.get("cleanup_results") or {}
    state_path = root / "status" / key
    state = read_json(state_path) if state_path.is_file() else {}
    txid = state.get("txid")
    stamp = None
    if isinstance(txid, str) and re.fullmatch(r"[a-fA-F0-9]{64}", txid):
        stamp = {"txid": txid, "url": EXPLORER + txid}

    return {
        "folio": folio,
        "report_sha256": report_hash,
        "title": content.get("title"),
        "reported_at": report.get("received_at"),
        "place": results.get("place_name") or report.get("place_name"),
        "volunteers": results.get("volunteers"),
        "waste_total_kg": results.get("total_weight_kg"),
        "report_text": content.get("text"),
        "stamp": stamp,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folio")
    parser.add_argument("--expect-txid")
    args = parser.parse_args()
    context = stamp_context(args.folio)
    if args.expect_txid and (context["stamp"] or {}).get("txid") != args.expect_txid:
        parser.error("The stored Stamp does not match the expected transaction")
    print(json.dumps(context, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

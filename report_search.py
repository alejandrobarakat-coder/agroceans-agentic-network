import argparse
import hashlib
import json
import math
import re
import unicodedata
from collections import defaultdict

from stamp_engine import ROOT, EXPLORER


def normalize(value):
    value = unicodedata.normalize("NFKD", str(value))
    return "".join(
        c for c in value if not unicodedata.combining(c)
    ).casefold()


def safe_text(value):
    return value[:300] if isinstance(value, str) else ""


def safe_number(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if math.isfinite(value) and value >= 0:
            return value
    return None


def search_reports(query, limit=10, root=ROOT):
    query = normalize(query).strip()
    if not 1 <= len(query) <= 240:
        raise ValueError("Invalid search query")

    terms = query.split()
    limit = max(1, min(int(limit), 20))

    publications = {}
    reports = defaultdict(list)

    for path in (root / "publications").glob("*.json"):
        publication = json.loads(path.read_text())
        folio = publication.get("folio")

        if not isinstance(folio, str):
            continue

        key = hashlib.sha256(folio.encode()).hexdigest() + ".json"

        if path.name != key:
            continue
        if publication.get("status") != "published":
            continue
        if (root / "archived" / key).exists():
            continue

        publications[folio] = publication

    for path in (root / "reports").glob("*.json"):
        raw = path.read_bytes()

        try:
            report = json.loads(raw)
        except ValueError:
            continue

        if not isinstance(report, dict):
            continue

        folio = report.get("event_id")
        if isinstance(folio, str) and folio in publications:
            reports[folio].append((raw, report))

    verified = 0
    matches = []

    for folio, publication in publications.items():
        candidates = reports.get(folio, [])

        if len(candidates) != 1:
            continue

        raw, report = candidates[0]
        digest = hashlib.sha256(raw).hexdigest()

        if digest != publication.get("original_report_sha256"):
            continue

        verified += 1

        content = report.get("content") or {}
        results = (
            report.get("cleanup_results")
            or content.get("cleanup_results")
            or {}
        )

        title = safe_text(content.get("title"))
        place = safe_text(
            results.get("place_name") or report.get("place_name")
        )

        searchable = normalize(
            " ".join([
                title, place,
                safe_text(report.get("activity")),
                safe_text(report.get("type")),
            ])
        )
        body = content.get('text')
        if isinstance(body, str):
            searchable += ' ' + normalize(body)

        if not all(term in searchable for term in terms):
            continue

        key = hashlib.sha256(folio.encode()).hexdigest() + ".json"
        state_path = root / "status" / key
        state = (
            json.loads(state_path.read_text())
            if state_path.is_file() else {}
        )

        txid = state.get("txid")
        stamp = (
            {"txid": txid, "url": EXPLORER + txid}
            if isinstance(txid, str)
            and re.fullmatch(r"[a-fA-F0-9]{64}", txid)
            else None
        )

        matches.append({
            "folio": folio,
            "title": title,
            "place": place,
            "reported_at": safe_text(report.get("received_at")),
            "volunteers": safe_number(results.get("volunteers")),
            "waste_total_kg": safe_number(
                results.get("total_weight_kg")
            ),
            "report_sha256": digest,
            "stamp": stamp,
        })

    matches.sort(
        key=lambda item: item["reported_at"],
        reverse=True,
    )

    return {
        "active_publications": len(publications),
        "verified_reports": verified,
        "total_matches": len(matches),
        "reports": matches[:limit],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()

    print(json.dumps(
        search_reports(args.query, args.limit),
        ensure_ascii=False,
        indent=2,
    ))

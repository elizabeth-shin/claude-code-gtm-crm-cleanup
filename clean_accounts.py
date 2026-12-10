#!/usr/bin/env python3
"""Clean a CRM account export.

Standardizes formats, merges duplicate accounts, and logs every change.
The input file is never modified.

Usage:
    python clean_accounts.py sample/accounts_export.csv
    python clean_accounts.py my_export.csv --out-dir output

Expected columns:
    account_name, website, contact_email, phone, state, owner, last_activity
"""

import argparse
import csv
import re
import sys
from datetime import date
from pathlib import Path

REQUIRED_COLUMNS = [
    "account_name", "website", "contact_email", "phone",
    "state", "owner", "last_activity",
]

# Company suffixes that should keep a fixed spelling after title-casing.
SUFFIXES = {"llc": "LLC", "inc": "Inc", "inc.": "Inc.", "co": "Co", "co.": "Co.",
            "corp": "Corp", "corp.": "Corp.", "ltd": "Ltd", "ltd.": "Ltd.",
            "lp": "LP", "llp": "LLP", "plc": "PLC", "gmbh": "GmbH"}

# Free email providers are never used to match accounts.
FREE_EMAIL_DOMAINS = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com",
                      "icloud.com", "aol.com", "proton.me", "protonmail.com"}

US_STATES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR",
    "california": "CA", "colorado": "CO", "connecticut": "CT", "delaware": "DE",
    "district of columbia": "DC", "florida": "FL", "georgia": "GA", "hawaii": "HI",
    "idaho": "ID", "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS",
    "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD",
    "massachusetts": "MA", "michigan": "MI", "minnesota": "MN", "mississippi": "MS",
    "missouri": "MO", "montana": "MT", "nebraska": "NE", "nevada": "NV",
    "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY",
    "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK",
    "oregon": "OR", "pennsylvania": "PA", "rhode island": "RI",
    "south carolina": "SC", "south dakota": "SD", "tennessee": "TN", "texas": "TX",
    "utah": "UT", "vermont": "VT", "virginia": "VA", "washington": "WA",
    "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY",
}
STATE_CODES = set(US_STATES.values())


# ---------- field rules ----------

def clean_name(value):
    value = re.sub(r"\s+", " ", value).strip()
    words = []
    for word in value.split(" "):
        key = word.lower()
        words.append(SUFFIXES.get(key, word[:1].upper() + word[1:].lower()))
    return " ".join(words)


def clean_website(value):
    value = value.strip().lower()
    value = re.sub(r"^https?://", "", value)
    value = re.sub(r"^www\.", "", value)
    return value.split("/")[0]


def clean_email(value):
    return value.strip().lower()


def clean_phone(value):
    """Format 10-digit US numbers as (415) 555-0101. Leave anything else as is."""
    raw = value.strip()
    if raw.startswith("+") and not raw.startswith("+1"):
        return raw  # international number: keep as entered
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    return raw


def clean_state(value):
    raw = re.sub(r"\s+", " ", value).strip()
    if raw.upper() in STATE_CODES:
        return raw.upper()
    return US_STATES.get(raw.lower(), raw)


def clean_text(value):
    return re.sub(r"\s+", " ", value).strip()


RULES = {
    "account_name": (clean_name, "standardized name (spaces, title case)"),
    "website": (clean_website, "reduced to bare domain"),
    "contact_email": (clean_email, "lowercased email"),
    "phone": (clean_phone, "US phone format"),
    "state": (clean_state, "two-letter state code"),
    "owner": (clean_text, "trimmed spaces"),
    "last_activity": (clean_text, "trimmed spaces"),
}


# ---------- matching ----------

def match_keys(row):
    """Keys that identify the same company: website domain and work email domain."""
    keys = set()
    if row["website"]:
        keys.add(row["website"])
    if "@" in row["contact_email"]:
        domain = row["contact_email"].split("@", 1)[1]
        if domain not in FREE_EMAIL_DOMAINS:
            keys.add(domain)
    return keys


def group_duplicates(rows):
    """Union rows that share any match key. Returns lists of row indexes."""
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for i, row in enumerate(rows):
        for key in match_keys(row):
            if key in seen:
                parent[find(i)] = find(seen[key])
            else:
                seen[key] = i

    groups = {}
    for i in range(len(rows)):
        groups.setdefault(find(i), []).append(i)
    return sorted(groups.values(), key=lambda g: g[0])


def activity_date(row):
    try:
        return date.fromisoformat(row["last_activity"])
    except ValueError:
        return date.min


# ---------- main ----------

def run(input_path, out_dir):
    input_path = Path(input_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with input_path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit(f"Missing columns: {', '.join(missing)}")
        original = list(reader)

    log = []

    def note(source_row, account, field, before, after, action, reason):
        log.append({"source_row": source_row, "account": account, "field": field,
                    "before": before, "after": after, "action": action, "reason": reason})

    # 1. Standardize every field. Row numbers match the spreadsheet (header is row 1).
    rows = []
    for n, raw in enumerate(original, start=2):
        row = {}
        for field in REQUIRED_COLUMNS:
            func, reason = RULES[field]
            before = raw.get(field) or ""
            after = func(before)
            row[field] = after
            if after != before:
                note(n, row.get("account_name") or after, field, before, after, "standardize", reason)
        row["_source_row"] = n
        rows.append(row)

    # 2. Merge duplicate groups, keeping the row with the most recent activity.
    clean = []
    for group in group_duplicates(rows):
        members = [rows[i] for i in group]
        if len(members) == 1:
            merged = dict(members[0])
        else:
            members.sort(key=activity_date, reverse=True)
            keeper = members[0]
            merged = dict(keeper)
            others = members[1:]
            shared = sorted(set.intersection(*(match_keys(m) for m in members)) or
                            set.union(*(match_keys(m) for m in members)))
            for other in others:
                note(other["_source_row"], keeper["account_name"], "(row)",
                     other["account_name"], keeper["account_name"], "merge",
                     f"duplicate of row {keeper['_source_row']} (shared domain: {', '.join(shared)}); "
                     f"kept row with most recent activity ({keeper['last_activity']})")
            # Fill blanks in the keeper from older rows rather than losing data.
            for field in REQUIRED_COLUMNS:
                if not merged[field]:
                    for other in others:
                        if other[field]:
                            merged[field] = other[field]
                            note(keeper["_source_row"], keeper["account_name"], field, "",
                                 other[field], "fill",
                                 f"blank in kept row; filled from row {other['_source_row']}")
                            break
        clean.append(merged)

    # 3. Flag problems that need a human instead of guessing.
    for row in clean:
        if not row["contact_email"]:
            note(row["_source_row"], row["account_name"], "contact_email", "", "",
                 "flag", "missing email; needs manual follow-up")
        if row["state"] and row["state"] not in STATE_CODES:
            note(row["_source_row"], row["account_name"], "state", row["state"], row["state"],
                 "flag", "not a recognized US state; left unchanged")

    clean_path = out_dir / "accounts_clean.csv"
    with clean_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=REQUIRED_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(clean)

    log_path = out_dir / "changes_log.csv"
    with log_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["source_row", "account", "field", "before",
                                               "after", "action", "reason"])
        writer.writeheader()
        writer.writerows(log)

    counts = {a: sum(1 for e in log if e["action"] == a)
              for a in ("standardize", "merge", "fill", "flag")}
    print(f"Read {len(original)} rows from {input_path}")
    print(f"Wrote {len(clean)} accounts to {clean_path}")
    print(f"Logged {len(log)} entries to {log_path}: "
          f"{counts['standardize']} standardized, {counts['merge']} merged, "
          f"{counts['fill']} filled, {counts['flag']} flagged")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean a CRM account export.")
    parser.add_argument("input", help="path to the CRM export CSV")
    parser.add_argument("--out-dir", default="output", help="folder for results (default: output)")
    args = parser.parse_args()
    run(args.input, args.out_dir)

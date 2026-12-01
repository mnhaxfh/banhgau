"""Build the bundled English–Vietnamese FTS5 dictionary from a versioned data snapshot."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


PROJECT = Path(__file__).resolve().parent.parent
SNAPSHOT = PROJECT / "data" / "open_dictionary" / "entries.tsv.gz"
OUTPUT = PROJECT / "data" / "dictionary.open.db"
POS = {
    "adj": "tính từ", "adv": "trạng từ", "noun": "danh từ", "verb": "động từ",
    "pron": "đại từ", "prep": "giới từ", "conj": "liên từ", "interj": "thán từ",
    "phrase": "cụm từ", "det": "từ hạn định", "article": "mạo từ",
}


def extract(source: Path) -> None:
    SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(source, "rt", encoding="utf-8") as raw, SNAPSHOT.open("wb") as snapshot, \
            gzip.GzipFile(filename="", mode="wb", mtime=0, fileobj=snapshot) as archive:
        with io.TextIOWrapper(archive, encoding="utf-8", newline="") as output:
            writer = csv.writer(output, delimiter="\t", lineterminator="\n")
            for line in raw:
                record = json.loads(line)
                if record.get("lang_code") != "en":
                    continue
                word = " ".join(record.get("word", "").lower().split())
                meanings = list(dict.fromkeys(" ".join(gloss.split())
                    for sense in record.get("senses", []) for gloss in sense.get("glosses", []) if gloss.strip()))
                if not word or not meanings:
                    continue
                ipas = [sound for sound in record.get("sounds", []) if sound.get("ipa")]
                selected = next((sound for sound in ipas if "US" in sound.get("tags", [])), ipas[0] if ipas else {})
                writer.writerow((word, selected.get("ipa", "").strip("/[]"),
                                 POS.get(record.get("pos"), record.get("pos", "")), "\n".join(meanings)))
    with source.open("rb") as data:
        print("Upstream SHA256:", hashlib.file_digest(data, "sha256").hexdigest())


def build(output: Path) -> int:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix="dictionary-", suffix=".db", dir=output.parent, delete=False) as file:
        temporary = Path(file.name)
    try:
        with closing(sqlite3.connect(temporary)) as conn, gzip.open(SNAPSHOT, "rt", encoding="utf-8", newline="") as data:
            conn.execute("""
                CREATE VIRTUAL TABLE dictionary USING fts5(
                    word, phonetic, pos, meaning_vi, tokenize='unicode61', prefix='2 3 4'
                )
            """)
            conn.executemany("INSERT INTO dictionary VALUES (?,?,?,?)", csv.reader(data, delimiter="\t"))
            count = conn.execute("SELECT COUNT(*) FROM dictionary").fetchone()[0]
            if count < 100_000:
                raise ValueError(f"Dictionary snapshot is incomplete: {count} entries")
            conn.execute("INSERT INTO dictionary(dictionary) VALUES ('optimize')")
            conn.commit()
        temporary.replace(output)
        return count
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path, help="Save the English entries from a Kaikki raw JSONL gzip file")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.extract:
        extract(args.extract)
    print(f"Dictionary built with {build(args.output)} entries.")


if __name__ == "__main__":
    main()

"""Download the current Scryfall Oracle Cards bulk archive."""

import json
import shutil
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen


BULK_INDEX_URL = "https://api.scryfall.com/bulk-data"
DESTINATION = Path(__file__).resolve().parents[1] / "data/raw/oracle-cards.jsonl.gz"
USER_AGENT = "mtg-knowledge-graph/0.1"


def download():
    index_request = Request(
        BULK_INDEX_URL,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urlopen(index_request, timeout=60) as response:
        index = json.load(response)
    oracle_cards = next(entry for entry in index["data"] if entry["type"] == "oracle_cards")

    archive_request = Request(
        oracle_cards["jsonl_download_uri"],
        headers={"User-Agent": USER_AGENT, "Accept": "application/gzip, */*;q=0.8"},
    )
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with urlopen(archive_request, timeout=60) as response, NamedTemporaryFile(
            dir=DESTINATION.parent, delete=False
        ) as archive:
            temporary_path = Path(archive.name)
            shutil.copyfileobj(response, archive)
            size = archive.tell()

        if size != oracle_cards["compressed_size"]:
            raise ValueError(
                f"Expected {oracle_cards['compressed_size']:,} bytes, received {size:,}"
            )
        temporary_path.replace(DESTINATION)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    print(f"Saved {size:,} bytes from snapshot {oracle_cards['updated_at']} to {DESTINATION}")


if __name__ == "__main__":
    try:
        download()
    except (OSError, ValueError, KeyError, StopIteration) as error:
        sys.exit(f"Scryfall download failed: {error}")

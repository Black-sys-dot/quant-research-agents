"""Downloads the approved price data and saves the untouched originals.

Usage: fetch_data.py [source ...]     add --again to ignore the saved copies

A saved file is used again instead of downloading it twice. Every file's address,
time and checksum go into data/manifest.json, so anyone can check they have the same data.
"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

from sources import BINANCE, KAGGLE, SOURCES

DATA = Path(__file__).parent / "data"


class DownloadError(Exception):
    pass


def download(url, tries=4, wait=2):
    """The file's bytes, or None if the source says it does not exist."""
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "research-download/1.0"})
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            if error.code not in (429, 500, 502, 503, 504):   # trying again will not help
                raise DownloadError(f"{url} said {error.code}") from error
            problem, pause = error, int(error.headers.get("Retry-After") or 0)
        except OSError as error:   # no internet, or too slow
            problem, pause = error, 0
        if attempt < tries - 1:
            time.sleep(max(pause, wait * 2 ** attempt))
    raise DownloadError(f"{url} failed {tries} times: {problem}")


def files_of(source, today):
    """Every (address, saved name) this source needs."""
    if source["provider"] == "kaggle":
        name = f"{source['dataset'].replace('/', '__')}__v{source['version']}__{source['file'].replace('/', '__')}"
        return [(KAGGLE.format(**source | {"file": quote(source["file"])}), name)]
    symbol, files = source["symbol"], []
    month = date.fromisoformat(source["first_month"] + "-01")
    while month < today.replace(day=1):   # finished months come as one file
        name = f"{symbol}-1d-{month:%Y-%m}.zip"
        files.append((f"{BINANCE}/monthly/klines/{symbol}/1d/{name}", name))
        month = (month + timedelta(days=32)).replace(day=1)
    while month < today:                  # this month comes as one file per day
        name = f"{symbol}-1d-{month}.zip"
        files.append((f"{BINANCE}/daily/klines/{symbol}/1d/{name}", name))
        month += timedelta(days=1)
    return files


def fetch(provider, url, name, manifest, again):
    path, key = DATA / "raw" / provider / name, f"{provider}/{name}"
    if path.exists() and not again:
        if key in manifest and hashlib.sha256(path.read_bytes()).hexdigest() != manifest[key]["sha256"]:
            raise DownloadError(f"{path} was changed after it was downloaded")
        if key in manifest:
            return key, manifest[key] | {"reused": True}
    content = download(url)
    if content is None:
        return key, None
    checksum = hashlib.sha256(content).hexdigest()
    if provider == "binance":   # Binance publishes a checksum next to every file
        published = download(url + ".CHECKSUM")
        if published is None or published.split()[0].decode() != checksum:
            raise DownloadError(f"{name} does not match the checksum Binance published")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return key, {"url": url, "sha256": checksum, "bytes": len(content),
                 "downloaded": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def fetch_all(sources, again=False, today=None):
    """sources: a list of entries like the ones in sources.py."""
    today = today or datetime.now(timezone.utc).date()
    manifest_file = DATA / "manifest.json"
    manifest = json.loads(manifest_file.read_text()) if manifest_file.exists() else {}
    wanted = {(s["provider"], url, file) for s in sources for url, file in files_of(s, today)}
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda job: fetch(*job, manifest, again), sorted(wanted)))
    missing = [key for key, entry in results if entry is None]
    reused = sum(bool(entry and entry.pop("reused", False)) for _, entry in results)
    manifest |= {key: entry for key, entry in results if entry}
    DATA.mkdir(exist_ok=True)
    manifest_file.write_text(json.dumps(dict(sorted(manifest.items())), indent=1))
    return (f"{len(results)} files: {len(results) - reused - len(missing)} downloaded, {reused} already saved, "
          f"{len(missing)} not published {missing or ''}")


if __name__ == "__main__":
    chosen = [a for a in sys.argv[1:] if a != "--again"] or list(SOURCES)
    if not set(chosen) <= set(SOURCES):
        sys.exit(f"choose from: {', '.join(SOURCES)}")
    print(fetch_all([SOURCES[name] for name in chosen], again="--again" in sys.argv))

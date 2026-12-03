"""Validated, resumable HTTP range transport for a disclosed public XLSX mirror."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time

import requests


def ranged_download(url: str, target: Path, size: int, workers: int = 12,
                    chunk_size: int = 131072) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    parts = target.parent / (target.name + ".parts")
    parts.mkdir(exist_ok=True)

    def fetch(start: int) -> Path:
        end = min(start + chunk_size, size) - 1
        part = parts / str(start)
        if part.exists() and part.stat().st_size == end - start + 1:
            return part
        for attempt in range(4):
            try:
                response = requests.get(url, params={"range_part": start},
                                        headers={"Range": f"bytes={start}-{end}"}, timeout=(15, 60))
                response.raise_for_status()
                expected = f"bytes {start}-{end}/{size}"
                if response.status_code != 206 or response.headers.get("Content-Range") != expected:
                    raise ValueError(f"Server did not honor the requested range: {expected}")
                if len(response.content) != end - start + 1:
                    raise ValueError("Truncated range response")
                part.write_bytes(response.content)
                return part
            except (requests.RequestException, ValueError):
                if attempt == 3:
                    raise
                time.sleep(attempt + 1)
        raise RuntimeError("Unreachable retry state")

    starts = range(0, size, chunk_size)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        ordered_parts = list(pool.map(fetch, starts))
    temporary = target.with_suffix(target.suffix + ".download")
    with temporary.open("wb") as result:
        for part in ordered_parts:
            result.write(part.read_bytes())
    if temporary.stat().st_size != size:
        raise ValueError("Assembled file size does not match the published size")
    temporary.replace(target)
    return target

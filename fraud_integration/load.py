"""Step 1: get the customer's files and load them exactly as sent."""
from __future__ import annotations

import urllib.request
import zipfile

from .common import ROOT, scalar


def download(config: dict, customer: str) -> None:
    settings = config["customers"][customer]
    folder = ROOT / config["raw_dir"] / customer
    if all((folder / f).exists() for f in settings["files"].values()):
        return
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / "download.zip"
    print(f"Downloading {settings['name']} ...")
    urllib.request.urlretrieve(settings["download"], archive)
    with zipfile.ZipFile(archive) as z:
        for name in settings["files"].values():
            z.extract(name, folder)
    archive.unlink()


def load(con, config: dict, customer: str) -> dict:
    """Load every column as text, so nothing is changed or dropped silently."""
    counts = {}
    for name, file in config["customers"][customer]["files"].items():
        path = ROOT / config["raw_dir"] / customer / file
        con.execute(
            f"create or replace table {name} as "
            "select * from read_csv(?, all_varchar = true, header = true)", [str(path)]
        )
        counts[name] = scalar(con, f"select count(*) from {name}")
    return counts

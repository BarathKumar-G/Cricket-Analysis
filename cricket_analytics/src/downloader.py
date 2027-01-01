from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

import requests

FORMATS = {
    "test": "tests",
    "odi": "odis",
    "t20i": "t20s",
    "t20": "t20s",
    "ipl": "ipl",
    "hundred": "hundred",
}


def download(root, kind, refresh=False):
    root.mkdir(parents=True, exist_ok=True)
    filename = FORMATS[kind] + "_json.zip"
    archive = root / filename
    if refresh or not archive.exists():
        with NamedTemporaryFile(dir=root, delete=False) as temp:
            path = Path(temp.name)
        try:
            with requests.get(
                "https://cricsheet.org/downloads/" + filename,
                stream=True,
                timeout=(10, 90),
            ) as response:
                response.raise_for_status()
                with path.open("wb") as output:
                    for chunk in response.iter_content(1024 * 128):
                        output.write(chunk)
            with ZipFile(path) as z:
                if z.testzip() or not any(n.endswith(".json") for n in z.namelist()):
                    raise ValueError("Invalid Cricsheet archive")
            path.replace(archive)
        finally:
            path.unlink(missing_ok=True)
    target = root / FORMATS[kind]
    target.mkdir(exist_ok=True)
    with ZipFile(archive) as z:
        for member in z.infolist():
            name = Path(member.filename).name
            if name.endswith(".json") and member.file_size < 32 * 1024 * 1024:
                file = target / name
                if refresh or not file.exists():
                    data = z.read(member)
                    file.write_bytes(data)
                yield file

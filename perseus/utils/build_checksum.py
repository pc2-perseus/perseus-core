import json
import hashlib
import pathlib
from os import listdir
from os.path import isfile, join
from simple_file_checksum import get_checksum

from perseus.version import PERSEUS_VERSION


def build_checksum():
    """
    Updates the build checksum for custom services and states.
    """
    for directory in ["services", "states"]:
        path = f"{pathlib.Path(__file__).parent.resolve()}/../{directory}/custom"
        sums = ""
        for file in [f for f in listdir(path) if isfile(join(path, f))]:
            if file != "build.json":
                sums = f"{sums}{get_checksum(f"{path}/{file}", algorithm="MD5")}"
        checksum = hashlib.md5(sums.encode()).hexdigest()
        with open(f"{path}/../build.json", encoding="utf-8") as handler:
            content = json.load(handler)
        if content["checksum"] != checksum or content["version"] != PERSEUS_VERSION:
            if content["version"] != PERSEUS_VERSION:
                content["version"] = PERSEUS_VERSION
                content["build"] = 0
            else:
                content["build"] += 1
            content["checksum"] = checksum
            with open(f"{path}/../build.json", "w", encoding="utf-8") as handler:
                handler.write(json.dumps(content))

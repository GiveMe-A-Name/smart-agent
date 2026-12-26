"""Frozen, separate final-head control using the same runner."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
import fetch
import experiment

HERE = fetch.HERE
fetch.CACHE = experiment.CACHE = HERE/'cache/final'
fetch.SOURCES = json.loads((HERE/'final_sources.json').read_text())


def configure():
    experiment.TASKS.update(json.loads((HERE/'final_tasks.json').read_text()))


if __name__=='__main__':
    if sys.argv[1]=='fetch':
        fetch.CACHE.mkdir(exist_ok=True,parents=True)
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(fetch.build,fetch.SOURCES))
    else:
        configure()
        experiment.launch(list(json.loads((HERE/'final_tasks.json').read_text())),int(sys.argv[1]))

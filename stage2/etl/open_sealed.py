"""The only permitted way to read the test-year outcomes. Every opening is logged."""

import time, duckdb


def open_sealed(path, log, who, reason):
    with open(log, 'a') as h:
        h.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\t{who}\t{reason}\n")
    return duckdb.connect(path, read_only=True)

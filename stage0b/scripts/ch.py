"""Shared rate-limited client. No key is held here: the environment adds it to requests."""

import json, time, threading, urllib.request, urllib.error

A = 'https://api.company-information.service.gov.uk'
_l = threading.Lock()
_n = [0.0]
GAP = 0.51  # one request every 0.51 s = 588 per 5 minutes (limit 600)


def _slot():
    with _l:
        t = max(time.time(), _n[0])
        _n[0] = t + GAP
    time.sleep(max(0, t - time.time()))


def get(url, tries=5):
    for i in range(tries):
        _slot()
        try:
            with urllib.request.urlopen(urllib.request.Request(url), timeout=40) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, None
            if e.code == 401:
                raise SystemExit('401 unauthorised')
            time.sleep(20 if e.code == 429 else 2 * (i + 1))
        except Exception:
            time.sleep(2 * (i + 1))
    return -1, None

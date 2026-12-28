"""Rate-limited Companies House client. No key is stored here.

Set CH_API_KEY to your own free key. In the original run the key was added outside the code, so this variable was not set.
The key goes to Companies House only: it is not passed on when a document request redirects to file storage.
"""

import base64, json, os, time, threading, urllib.request, urllib.error

API = 'https://api.company-information.service.gov.uk'


class Host:
    """One request every 0.51 seconds, or 588 per five minutes. The limit is 600."""

    def __init__(self, gap=0.51):
        self.lock, self.next, self.gap = threading.Lock(), 0.0, gap

    def wait(self):
        with self.lock:
            t = max(time.time(), self.next)
            self.next = t + self.gap
        time.sleep(max(0, t - time.time()))


MAIN, DOC = Host(), Host()


def request(url, headers=None):
    r = urllib.request.Request(url, headers=headers or {})
    key = os.environ.get('CH_API_KEY')
    if key:
        r.add_unredirected_header('Authorization', 'Basic ' + base64.b64encode(f'{key}:'.encode()).decode())
    return r


def fetch(url, host, headers=None, tries=6, raw=False):
    """Returns (status, body). 404 and 406 are real answers. -1 means it failed after all retries."""
    for i in range(tries):
        host.wait()
        try:
            with urllib.request.urlopen(request(url, headers), timeout=60) as r:
                b = r.read()
                return r.status, (b if raw else json.loads(b))
        except urllib.error.HTTPError as e:
            if e.code in (404, 406):
                return e.code, None  # 406: that file format does not exist
            if e.code == 401:
                raise SystemExit('401 unauthorised: check CH_API_KEY')
            time.sleep(20 if e.code == 429 else 2 * (i + 1))
        except Exception:
            time.sleep(2 * (i + 1))
    return -1, None

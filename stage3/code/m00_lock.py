"""Hash everything that decides the test result, so that nothing can change unnoticed. Usage: m00_lock.py <distress.duckdb> <sealed.duckdb> <locked_models.joblib> <LOCK.json>"""
import sys, os, json, time, hashlib
here = os.path.dirname(os.path.abspath(__file__)); db, sealed, models, out = sys.argv[1:5]; h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
F = {'distress.duckdb': db, 'SEALED_test_outcomes.duckdb': sealed, 'locked_models.joblib': models, **{n: f'{here}/{n}' for n in ('data.py', 'models.py', 'evaluate.py', 'm01_fit.py', 'm02_score.py', 'open_sealed.py')}}
json.dump({'locked_at_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'files': {k: h(p) for k, p in F.items()}}, open(out, 'w'), indent=1); print(open(out).read())

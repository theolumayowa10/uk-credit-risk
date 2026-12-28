set -e; cd "$(dirname "$0")"; P=${1:-/tmp/pbip}; rm -rf "$P"; python3 p02_model.py "$P" ${3:-}; python3 p03_report.py "$P" /tmp/scaf/Distress.Report/StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU10.json
DOTNET_ROOT=/tmp/dn/env/lib/dotnet /tmp/dn/env/lib/dotnet/dotnet /tmp/tom/out/tom.dll "$P/Distress.SemanticModel/definition"
python3 p04_schema_check.py "$P" /tmp/gh/json-schemas; powerbi-report-author validate "$P/Distress.Report" | python3 -c "import json,sys; d=json.load(sys.stdin)['data']; print('Microsoft report validator errors:', d['errorCount'], 'warnings:', sorted(d['diagnostics']))"
python3 p05_measures.py data /tmp/st3/test_result.json /tmp/tests; python3 p06_preview.py "$P" data /tmp/st3/test_result.json /tmp/vl/node_modules ${2:-/tmp/prev}

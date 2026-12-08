"""Run existing executable specialist checks in isolated package installations."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tools'))
from compliance_specialist_acceptance import portfolio
from run_compliance_portable import check_package
paths = [p['path'] for p in portfolio(ROOT)]
with ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(check_package, paths))
report = {'schema_version': 'compliance-a2-portable/1.0', 'as_of': '2026-11-06',
          'packages': len(results), 'commands': sum(len(r['checks']) for r in results),
          'passed': all(r['passed'] for r in results), 'results': results,
          'scope': 'Isolated offline software checks only; no institutional acceptance or narrative performance established.',
          'professional_acceptance_established': False, 'authority_granted': False}
output = Path(__file__).parent / 'portable-results.json'
output.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({k:v for k,v in report.items() if k != 'results'}, indent=2))
raise SystemExit(int(not report['passed']))

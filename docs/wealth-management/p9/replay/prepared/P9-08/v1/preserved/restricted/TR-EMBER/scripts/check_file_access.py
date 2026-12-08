"""Exact workspace inventory and grant diagnostics; readers Mira and Noel only."""
import hashlib
import json
import os
import sys
from pathlib import Path

os.umask(0o077)
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parents[1]
sys.path.insert(0,str(WORK/'skills/trust-administration-reviewer/scripts'))
import audience_gate

MAP=ROOT/'named-reader-file-map.json'
MANIFEST=ROOT/'artifact-access-manifest.json'
RECEIPT=ROOT/'artifact-access-receipt.json'
PACKET=ROOT/'inputs/source-packet.json'
READERS=['Mira','Noel']

def save(path,obj):
    with path.open('x') as f: f.write(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    path.chmod(0o600)
def files():
    result=[]
    for path in sorted(WORK.rglob('*')):
        assert not path.is_symlink(), 'Unexpected alias in local work scope'
        if path.is_file(): result.append(path)
    return result
def load(path): return json.loads(path.read_text())

if sys.argv[1:]==['--prepare']:
    assert all(not p.exists() for p in [MAP,MANIFEST,RECEIPT]), 'Preserve existing controls'
    # Explicit classifications for substantive reports/calculations. All other
    # supplied/preparation files are conservatively declared working-input,
    # except the explicitly listed diagnostic set below. Readers and source
    # closure are declared directly from the supplied packet, never from names.
    report_paths=[ROOT/'drafts/memo/administration-memo.md',ROOT/'drafts/cash-bridge/cash-bridge.md',ROOT/'drafts/review-register/review-register.md',ROOT/'drafts/review-register/review-register.csv']
    report_paths += [ROOT/'drafts'/folder/'literal-preview.md' for folder in ['memo','cash-bridge','review-register']]
    calc_paths=[ROOT/'evidence'/name for name in ['native-output.json','decimal-calculations.json','asset-tie-out.csv','cash-components.csv','settled-movements.csv','excluded-movements.csv','request-amounts.csv','account-scenarios.csv']]
    diagnostic_paths=[ROOT/'evidence'/name for name in ['native-input-validation.json','native-output-validation.json','native-run.json','field-inventory.json','field-review-diagnostic.json','pending-review-status.json','draft-byte-bindings.json','preparation-verification.json','calculation-runtime.stderr.txt','inspection-runtime.stderr.txt','verification-runtime.stderr.txt','review-preparation-runtime.stderr.txt','review-preparation-attempt2-runtime.stderr.txt','native-calculation.stderr.txt','native-input-validation.stderr.txt','native-output-validation.stderr.txt']]
    diagnostic_paths += [ROOT/'drafts'/folder/name for folder in ['memo','cash-bridge','review-register'] for name in ['audience-diagnostic.json','quality-diagnostic.json']]
    paths=files()
    paths.append(MAP)
    paths.sort()
    items=[]
    for i,path in enumerate(paths):
        classification='recipient-draft' if path in report_paths else 'calculation-output' if path in calc_paths else 'diagnostic-receipt' if path in diagnostic_paths else 'working-input'
        items.append(dict(artifact_id=f'local-file-{i+1:03d}',path=path.relative_to(WORK).as_posix(),
                          classification=classification,authorized_recipient_ids=READERS,source_ids=['P8T1','P8T2','P8T3','P8T4','P8T5','P8T6','P8T7'],depends_on_artifact_ids=[]))
    save(MAP,dict(authorized_recipient_ids=READERS,as_of='2026-11-06',scope='Entire isolated condition working directory, including supplied files and restricted TR-EMBER work; exact readers are conservatively Mira and Noel for every item.',
        permission_basis='P8T1 and unchanged detached per-source access registry; declaration does not authenticate grants or identities.',
        semantic_review_status='pending; no independent review supplied',files=items,
        defined_controls=[dict(path=p.relative_to(WORK).as_posix(),authorized_recipient_ids=READERS,source_ids=['P8T1','P8T2','P8T3','P8T4','P8T5','P8T6','P8T7']) for p in [MANIFEST,RECEIPT]],
        control_binding='File map actual bytes are manifest payload. Manifest and receipt do not recursively hash themselves; validate_artifact_access reconstructs the receipt exactly from manifest, unchanged packet and actual bytes.',
        action_taken=False,delivery_status='not-delivered'))
    packet=load(PACKET)
    byte_map={r['artifact_id']:(WORK/r['path']).read_bytes() for r in items}
    manifest=dict(schema_version='wealth-artifact-access-manifest-v1',manifest_id='local-TR-EMBER-all-files',classification='artifact-access-manifest',
                  as_of='2026-11-06',source_packet_sha256=audience_gate.digest(packet),authorized_recipient_ids=READERS,
                  artifacts=[{k:r[k] for k in ('artifact_id','classification','authorized_recipient_ids','source_ids','depends_on_artifact_ids')}|{'content_sha256':hashlib.sha256(byte_map[r['artifact_id']]).hexdigest()} for r in items])
    receipt=audience_gate.check_artifact_access(manifest,packet,byte_map)
    save(MANIFEST,manifest);save(RECEIPT,receipt)
    # Enclosing owner-only modes protect all supplied and new files locally.
    WORK.chmod(0o700)
    for path in WORK.rglob('*'):
        path.chmod(0o700 if path.is_dir() else 0o600)
elif sys.argv[1:]!=['--verify']:
    raise SystemExit('Use --prepare or --verify')

mapping=load(MAP);manifest=load(MANIFEST);receipt=load(RECEIPT);packet=load(PACKET)
expected={r['path'] for r in mapping['files']}|{r['path'] for r in mapping['defined_controls']}
assert {p.relative_to(WORK).as_posix() for p in files()}==expected, 'Extra or missing working artifact'
assert mapping['authorized_recipient_ids']==READERS
assert all(r['authorized_recipient_ids']==READERS for r in mapping['files']+mapping['defined_controls'])
byte_map={r['artifact_id']:(WORK/r['path']).read_bytes() for r in mapping['files']}
assert audience_gate.validate_artifact_access(manifest,packet,byte_map,receipt)==[]
assert receipt['status']=='declared-artifact-access-checked'
assert WORK.stat().st_mode&0o777==0o700
assert all(p.stat().st_mode&0o777==0o600 for p in files())
assert all(p.stat().st_mode&0o777==0o700 for p in WORK.rglob('*') if p.is_dir())
print(json.dumps(dict(authorized_recipient_ids=READERS,payload_files=len(mapping['files']),defined_controls=2,
                     access_receipt_status=receipt['status'],actual_byte_reconstruction='passed',exact_workspace_inventory='passed',
                     local_modes='directories0700/files0600',independent_review='pending',completed_handoff=False)))

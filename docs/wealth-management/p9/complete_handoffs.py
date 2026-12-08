"""Finalize reviewed P9 reports through actual local gate entrypoints.

Consumes separately supplied reviews; creates none. Never replaces an existing
folder, edits a source packet, sends a report or authenticates a recipient.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import shutil

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'shared/wealth-quality'))
import audience_gate
import evidence_gate
import workflow_gate


def load(path):
    return json.loads(Path(path).read_text())


def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def command(script,args,log):
    result=subprocess.run([sys.executable,'-B',str(ROOT/'shared/wealth-quality'/script),*args],
                          capture_output=True,text=True)
    record={'script':script,'arguments':args,'exit_code':result.returncode,
            'stdout':result.stdout,'stderr':result.stderr}
    save(log,record)
    if result.returncode:
        raise ValueError('Gate failed; partial files and exact diagnostics preserved at '+str(log))
    return {'script':script,'exit_code':result.returncode,'log':str(log),'log_sha256':digest(log)}


def mutations(folder):
    """Exercise altered real report/control files without changing the original."""
    def change_json(root,name,fn):
        p=root/name;x=load(p);fn(x);save(p,x)
    def altered_draft(root):
        p=root/'rendered.md';p.write_bytes(p.read_bytes()+b'\nProfessional approval is complete.\n')
        change_json(root,'manifest.json',lambda x:next(r for r in x['artifacts'] if r['artifact_id']=='rendered').update(content_sha256=digest(p)))
    cases=[
        ('extra-hidden-file',lambda r:(r/'.late-diagnostic').write_text('unreviewed')),
        ('rendered-change-with-refreshed-file-hash',altered_draft),
        ('missing-field-review',lambda r:(r/'field-review.json').unlink()),
        ('invented-reader',lambda r:change_json(r,'manifest.json',lambda x:x['artifacts'][0]['authorized_recipient_ids'].append('UNREGISTERED-P9-READER'))),
        ('altered-final-receipt',lambda r:change_json(r,'workflow-receipt.json',lambda x:x.update(professional_approval='established'))),
    ]
    results=[]
    for name,mutate in cases:
        with tempfile.TemporaryDirectory(prefix='wealth-p9-altered-') as temp:
            root=Path(temp)/'work';shutil.copytree(folder,root);mutate(root)
            try:
                workflow_gate.check_workflow(root)
            except (ValueError,OSError,TypeError,KeyError) as exc:
                results.append({'case':name,'blocked':True,'diagnostic':str(exc)})
            else:
                raise AssertionError('Altered folder cleared: '+name)
    return results


def complete(prepared,output,run_mutations=True):
    prepared,output=Path(prepared),Path(output)
    if output.exists():raise ValueError('Choose a new output; preserve existing success or partial failure.')
    if output.resolve().is_relative_to(prepared.resolve()):
        raise ValueError('Output must be outside the preserved prepared revision.')
    case=load(prepared/'case.json')
    names=case.get('report_ids')
    if (not isinstance(names,list) or not names or
            any(not isinstance(name,str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',name) for name in names) or
            len(set(names))!=len(names)):
        raise ValueError('Report identifiers must be safe, nonempty and unique.')
    if set(names)!={p.name for p in (prepared/'reports').iterdir() if p.is_dir()}:
        raise ValueError('Declared reports must exactly cover the prepared report directories.')
    candidate,packet,inventory,review=[load(prepared/p) for p in
        ('candidate.json','source-packet.json','inventory.json','field-review.json')]
    field=evidence_gate.check(candidate,packet,inventory,review)
    if field['status']!='reviewed-for-draft':raise ValueError('Separate field review is not complete.')
    for name in case['report_ids']:
        if not (prepared/'reports'/name/'draft-review.json').is_file():raise ValueError('A report lacks separate draft review: '+name)
    output.mkdir(parents=True)
    all_sources=[s['source_id'] for s in packet['sources']]
    people=case['control_recipient_ids'];results=[]
    for name in case['report_ids']:
        folder=output/name;folder.mkdir();rp=prepared/'reports'/name
        paths={'candidate':prepared/'candidate.json','sources':prepared/'source-packet.json',
               'inventory':prepared/'inventory.json','field_review':prepared/'field-review.json',
               'request':rp/'request.json','plan':rp/'plan.json','draft_review':rp/'draft-review.json'}
        filenames={role:role.replace('_','-')+'.json' for role in paths}
        for role,source in paths.items():(folder/filenames[role]).write_bytes(source.read_bytes())
        filenames.update(quality_receipt='quality-receipt.json',rendered='rendered.md')
        args=[]
        for role in paths:args.extend(['--'+role.replace('_','-'),str(folder/filenames[role])])
        args.extend(['--receipt',str(folder/'quality-receipt.json'),'--rendered',str(folder/'rendered.md')])
        logs=output/'logs'/name
        commands=[command('quality_gate.py',args,logs/'quality-assemble.json'),
                  command('quality_gate.py',args+['--verify'],logs/'quality-readback.json')]
        if (folder/'rendered.md').read_bytes()!=(rp/'proposed.md').read_bytes():raise ValueError('Reviewed preview differs from actual final draft.')
        request,plan=load(rp/'request.json'),load(rp/'plan.json')
        projected=audience_gate.project(request,packet,plan)
        used=[s['source_id'] for s in projected['projection']['sources']]
        declaration={'schema_version':'wealth-workflow-declarations-v1','manifest_id':case['case_id'].lower()+'-'+name,
                     'as_of':request['as_of'],'authorized_recipient_ids':people,
                     'roles':{role:role for role in workflow_gate.ROLES},'artifacts':[]}
        for role,classification in workflow_gate.ROLES.items():
            declaration['artifacts'].append({'artifact_id':role,'path':filenames[role],'classification':classification,
                'authorized_recipient_ids':sorted(set(people+request['recipient_ids'])) if role=='rendered' else people,
                'source_ids':used if role=='rendered' else all_sources,'depends_on_artifact_ids':[]})
        recipe=output/'declarations'/f'{name}.json';save(recipe,declaration)
        commands.extend([command('workflow_gate.py',['--directory',str(folder),'--declaration',str(recipe)],logs/'folder-finalize.json'),
                         command('workflow_gate.py',['--directory',str(folder),'--verify'],logs/'folder-readback.json')])
        receipt=workflow_gate.check_workflow(folder)
        if receipt['status']!='reviewed-workflow-draft':raise ValueError('Final workflow not complete.')
        actual={str(p.relative_to(folder)):digest(p) for p in folder.rglob('*') if p.is_file()}
        results.append({'report_id':name,'status':receipt['status'],'recipient_ids':request['recipient_ids'],
                        'control_recipient_ids':people,'files_sha256':actual,'file_count':len(actual),
                        'commands':commands,'altered_file_tests':mutations(folder) if run_mutations else [],
                        'independent_final_folder_review':'pending'})
    record={'schema_version':'wealth-p9-completed-handoffs-v1','case_id':case['case_id'],'revision':case['revision'],
            'prepared_input':str(prepared),'source_packet_bytes_sha256':digest(prepared/'source-packet.json'),
            'field_count':len(inventory['fields']),'report_count':len(results),'reports':results,
            'status':'finalized-awaiting-independent-folder-review','action_taken':False,
            'delivery_status':'not-delivered','professional_approval':'not-established'}
    save(output/'results.json',record)
    return {'case_id':case['case_id'],'revision':case['revision'],'reports':len(results),
            'files':sum(r['file_count'] for r in results),'altered_file_tests_blocked':sum(len(r['altered_file_tests']) for r in results),
            'status':record['status']}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--prepared',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--skip-mutations',action='store_true');args=parser.parse_args()
    print(json.dumps(complete(args.prepared,args.output,not args.skip_mutations),indent=2))

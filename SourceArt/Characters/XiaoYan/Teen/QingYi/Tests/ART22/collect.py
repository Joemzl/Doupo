"""Read one existing workshop receipt. No submission or polling side effects."""
import argparse
from pathlib import Path
import hashlib
import json
import re
import shutil
import struct

ROOT = Path(__file__).resolve().parent
ART = Path.home() / '.magiclomix/studio/artstudio'
OUT = ROOT / 'XiaoYan_Teen_QingYi_Ring_H35_v01.glb'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def collect(run, archive):
    spec = read(ROOT / 'manifest.json')
    flow, node = spec['flow'], spec['node']
    require(re.fullmatch(r'Doupo_[A-Za-z0-9_]+', flow), 'Unexpected flow')
    require(re.fullmatch(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}', run), 'Run UUID required')
    folder = ART / 'workflows' / flow
    r = read(folder / 'runs' / (run + '.json'))
    require((r['flow_id'], r['run_id'], r['target_node_id']) == (flow, run, node), 'Wrong receipt')

    def match(key):
        hits = [item for item in r.get(key, []) if item['node_id'] == node]
        require(len(hits) <= 1, 'Ambiguous ' + key)
        return hits[0] if hits else {}

    plan, local, cloud, receipt = map(match, ['plan', 'node_states', 'cloud_jobs', 'receipts'])
    require(plan['parameters']['model'] == spec['model'], 'Wrong model')
    bindings = plan['input_bindings']
    ports = {'main_view', 'back_view', 'left_view', 'right_view'}
    require(len(bindings) == 4 and {e['target_port'] for e in bindings} == ports, 'Require all four views')
    for edge in bindings:
        port = edge['target_port']
        src, = [x for x in r['plan'] if x['node_id'] == edge['node_id']]
        h = spec['views'][port]['sha256']
        require(src['parameters']['revision'] == h == digest(ROOT / 'Views' / (port + '.png')), port)
    status = dict(flow=flow, run=run, model=spec['model'], views=4,
                  state=r['execution_state'], local=local.get('state'), cloud=cloud.get('status'),
                  error=local.get('error_code'), reused=receipt.get('reused'),
                  settlement=(cloud.get('settlement') or {}).get('state'))
    print(json.dumps(status))
    if not (r['ok'] and status['local'] == status['cloud'] == 'succeeded'):
        return 2
    output = receipt['output']
    rel = output['relative_path']
    require(re.fullmatch(r'ai-generated/[0-9a-f]{64}/(?:original|consumer)\.glb', rel), 'Unexpected output')
    source = (ART / 'assets' / rel).resolve(strict=True)
    require(source.is_relative_to((ART / 'assets').resolve()), 'Path outside asset library')
    require(digest(source) == output['revision'], 'Hash mismatch')
    with source.open('rb') as fp:
        magic, version, total, size, kind = struct.unpack('<4sIII4s', fp.read(20))
        require((magic, version, total, kind) == (b'glTF', 2, source.stat().st_size, b'JSON'), 'Invalid GLB')
        gltf = json.loads(fp.read(size))
    require(gltf.get('meshes'), 'No mesh')
    require(not any('uri' in x for x in gltf['buffers'] + gltf.get('images', [])), 'External dependency')
    print(json.dumps(dict(sha256=output['revision'], triangles=output.get('triangles'),
                          bytes=total, images=len(gltf.get('images', [])))))
    if archive:
        if not OUT.exists():
            with source.open('rb') as src, OUT.open('xb') as dst:
                shutil.copyfileobj(src, dst)
        require(digest(OUT) == output['revision'], 'Existing archive differs. No overwrite.')
        print('Verified', OUT.name)
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('run_id')
    parser.add_argument('--archive', action='store_true')
    args = parser.parse_args()
    raise SystemExit(collect(args.run_id, args.archive))

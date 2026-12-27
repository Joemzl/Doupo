"""Offline handoff for MagicLomix Tripo H3.5. No GUI, requests or workflow writes."""
import argparse
import json
from pathlib import Path
import runpy
from shutil import copyfileobj

from PIL import Image

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
api = runpy.run_path(str(ROOT / '.agents/skills/magiclomix-modeling/scripts/check_tripo.py'))
require, inside, digest = (api[k] for k in ('require', 'inside', 'digest'))
PORTS = ('main_view', 'back_view', 'left_view', 'right_view')


def views(manifest):
    """Validate actual PNGs before importing. A human still checks direction and framing."""
    spec = api['read'](manifest)
    items = spec['views']
    require(set(items) == set(PORTS), 'Need four named ports')
    images = {}
    for port in PORTS:
        item = items[port]
        path = inside(manifest.parent, item['file'])
        require(path.suffix.lower() == '.png' and 0 < path.stat().st_size <= 8388608,
                f'{port}: expected PNG <= 8 MiB')
        require(digest(path) == item['sha256'].lower(), f'{port}: source digest mismatch')
        with Image.open(path) as im:
            require(im.format == 'PNG' and im.n_frames == 1, 'Expected a single PNG per view')
            im.load()
            images[port] = (path, im.size)
    require(len({p for p, _ in images.values()}) == 4, 'Duplicate source path')
    require(len({s for _, s in images.values()}) == 1, 'Inconsistent frame dimensions')
    require(len({v['sha256'].lower() for v in items.values()}) > 1, 'Four identical files')
    return spec, images


def recover(manifest, studio, run, out):
    spec, images = views(manifest)
    report = api['check'](manifest, studio, 'receipt', run)
    require(report['job_link'] == 'verified', 'Missing job/request binding')
    require(report['glb'].endswith('/original.glb'), 'Need the original, not a consumer derivative')
    source = inside(studio / 'assets', report['glb'])
    require(out.parent.resolve(strict=True).is_relative_to(ROOT) and out.name not in ('', '.', '..'),
            'Use a new directory under an existing worktree folder')
    out.mkdir(exist_ok=False)
    # An interrupted batch is never reused. Only the final manifest marks completion.
    (out / 'Views').mkdir()
    for port, (path, _) in images.items():
        dest = out / 'Views' / (port + '.png')
        with path.open('rb') as src, dest.open('xb') as dst:
            copyfileobj(src, dst)
        spec['views'][port]['file'] = dest.relative_to(out).as_posix()
        require(digest(dest) == spec['views'][port]['sha256'].lower(), 'Input changed during copy')
    model = out / 'original.glb'
    with source.open('rb') as src, model.open('xb') as dst:
        copyfileobj(src, dst)
    api['check_glb'](model, report['glb_sha256'])
    spec['output'] = {k: report[k] for k in ('run_id', 'receipt_sha256', 'job_link',
                                             'reused', 'settlement', 'observed_original_request')}
    spec['output'].update(file=model.name, sha256=report['glb_sha256'], workshop_file=report['glb'])
    spec['approved_for_release'] = False
    with (out / 'manifest.json').open('x', encoding='utf-8') as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
        f.write('\n')
    return api['check'](out / 'manifest.json', studio, 'local', None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--studio', type=Path, default=Path.home() / '.magiclomix/studio/artstudio')
    parser.add_argument('--run', help='Existing successful UUID. Omit for PNG checks only.')
    parser.add_argument('--out', type=Path, help='New local batch directory. Required with --run.')
    args = parser.parse_args()
    if (args.run is None) != (args.out is None):
        parser.error('Use --run and --out together')
    try:
        if args.run is None:
            _, images = views(args.manifest)
            result = dict(ports=list(images), size=images[PORTS[0]][1], billing='not_checked')
        else:
            result = recover(args.manifest, args.studio, args.run, args.out)
        print(json.dumps(result))
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as e:
        parser.exit(1, f'Check failed: {e}\n')

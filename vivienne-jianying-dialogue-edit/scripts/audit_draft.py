#!/usr/bin/env python3
"""Read-only comparison of explicitly bound text/audio fields in plaintext drafts."""
import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def audit(plan, draft, bindings, plan_root, draft_root):
    errors, uncovered, checked = [], [], []
    report = dict(scope='bound_native_text_audio_fields', errors=errors,
                  uncovered=uncovered, checked=checked, status='partial',
                  native_preview='unverified', audio_review='unverified',
                  unverified=['yellow_color_and_ranges', 'animation', 'zoom_keyframes',
                              'video_cut_mapping', 'unbound_tracks', 'registration',
                              'audible_onset_evidence', 'semantic_quality'])

    def num(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError('expected finite number')
        return v

    def require(ok, message):
        if not ok:
            errors.append(message)

    def close(actual, expected, label):
        require(abs(num(actual) - num(expected)) <= tolerance, label + ': timing mismatch')

    def path(value, root):
        if not isinstance(value, str) or not value:
            raise ValueError('missing file path')
        p = Path(value).expanduser()
        return p if p.is_absolute() else root / p

    def interval(segment, name):
        t = segment[name]
        start, duration = num(t['start']), num(t['duration'])
        if start < 0 or duration <= 0:
            raise ValueError('invalid ' + name)
        return start, duration

    try:
        if plan['schema_version'] != 1:
            raise ValueError('unsupported plan schema')
        fps = float(Fraction(str(plan['fps'])))
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError('invalid fps')
        tolerance = 1000000 / fps + 1  # one output frame plus microsecond rounding
        close(draft['duration'], num(plan['duration_frames']) * 1000000 / fps, 'draft duration')
        require(abs(num(draft['fps']) - fps) < .001, 'draft fps mismatch')
        index, materials = {}, {}
        for track in draft['tracks']:
            for s in track['segments']:
                if s['id'] in index:
                    raise ValueError('duplicate native segment ID')
                index[s['id']] = (track['type'], s)
        for values in draft['materials'].values():
            if isinstance(values, list):
                for m in values:
                    if isinstance(m, dict) and m.get('id'):
                        if m['id'] in materials:
                            raise ValueError('duplicate material ID')
                        materials[m['id']] = m
        bound = bindings['events']
        if not isinstance(bound, dict) or not isinstance(plan['events'], list):
            raise ValueError('invalid event arrays/bindings')
        ids = [e['id'] for e in plan['events']]
        if len(set(ids)) != len(ids):
            raise ValueError('duplicate plan event ID')
        require(not (set(bound) - set(ids)), 'binding references unknown plan event')
        if not ids:
            uncovered.append('no events to compare')
        used = set()
        for e in plan['events']:
            eid = e['id']
            binding = bound.get(eid, {})
            for kind, track_type in [('subtitle', 'text'), ('sound', 'audio')]:
                key = kind + '_segment_id'
                native_id = binding.get(key)
                if kind == 'sound' and e['sound'] is None:
                    require(not native_id, eid + ': unexpected bound sound')
                    continue
                if not native_id:
                    uncovered.append(eid + ': unbound ' + kind)
                    continue
                try:
                    if native_id in used:
                        uncovered.append(eid + ': shared segment requires manual review')
                        continue
                    used.add(native_id)
                    actual_type, s = index[native_id]
                    if actual_type != track_type:
                        raise ValueError('wrong track type')
                    if num(s.get('speed', 1)) != 1 or s.get('reverse', False):
                        uncovered.append(eid + ': speed/reverse not supported')
                        continue
                    if s.get('visible') is False:
                        errors.append(eid + ': bound segment hidden')
                    start, duration = interval(s, 'target_timerange')
                    m = materials[s['material_id']]
                    expected = e[kind]
                    if kind == 'subtitle':
                        close(start, expected['start_frame'] * 1000000 / fps, eid + ': subtitle start')
                        close(start + duration, expected['end_frame'] * 1000000 / fps, eid + ': subtitle end')
                        content = json.loads(m['content'])
                        require(e['phrase'] in content['text'], eid + ': subtitle phrase missing')
                        checked.append(eid + ': subtitle interval and text only')
                    else:
                        src_start, src_duration = interval(s, 'source_timerange')
                        close(duration, src_duration, eid + ': 1x sound duration')
                        close(src_start, expected['source_in_seconds'] * 1000000, eid + ': sound source in')
                        close(start, expected['timeline_start_seconds'] * 1000000, eid + ': sound timeline')
                        onset_in_source = num(expected['audible_onset_seconds']) * 1000000
                        require(src_start <= onset_in_source < src_start + src_duration,
                                eid + ': audible onset trimmed out')
                        close(start + onset_in_source - src_start,
                              e['target_frame'] * 1000000 / fps, eid + ': sound onset')
                        volume = num(s['volume'])
                        require(volume > 0 and abs(volume - 10 ** (num(expected['gain_db']) / 20)) < .001,
                                eid + ': sound gain mismatch')
                        a, b = path(m['path'], draft_root), path(expected['file'], plan_root)
                        require(a.is_file() and b.is_file(), eid + ': sound file missing')
                        if a.is_file() and b.is_file():
                            require(digest(a) == digest(b), eid + ': sound bytes differ')
                        checked.append(eid + ': sound timing, gain and file identity')
                except (KeyError, TypeError, ValueError, OSError, OverflowError) as exc:
                    errors.append(eid + ': ' + kind + ': ' + str(exc))
    except (KeyError, TypeError, ValueError, AttributeError, ZeroDivisionError, OverflowError) as exc:
        errors.append('unsupported or malformed input: ' + str(exc))
    report['status'] = 'fail' if errors else ('partial' if uncovered else 'pass_supported_fields')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('plan', 'draft', 'bindings'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        report = audit(*(json.loads(p.read_text()) for p in (args.plan, args.draft, args.bindings)),
                       args.plan.resolve().parent, args.draft.resolve().parent)
    except (OSError, ValueError) as exc:
        report = dict(status='fail', scope='bound_native_text_audio_fields', errors=[str(exc)],
                      native_preview='unverified', audio_review='unverified')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return {'fail': 1, 'partial': 2, 'pass_supported_fields': 0}[report['status']]


if __name__ == '__main__':
    raise SystemExit(main())

"""Read-only draft checks and version-bound review state. No Jianying mutations."""
import hashlib
import json
import math
from pathlib import Path

from timeline import GateError, Timeline, frame_at
from zoom import compile_zoom, check_zoom

REVIEW_NAMES = ['semantic_review', 'native_preview', 'cut_listening', 'sfx_listening', 'full_listening']


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'), parse_constant=lambda s: (_ for _ in ()).throw(ValueError(f'Non-finite JSON: {s}')))


def path_hash(path):
    path = Path(path)
    if path.is_file():
        return digest(path)
    if path.is_dir():
        files = sorted(p for p in path.rglob('*') if p.is_file())
        if not files:
            raise ValueError(f'Empty resource directory: {path}')
        return object_hash({str(p.relative_to(path)): digest(p) for p in files})
    raise ValueError(f'Missing resource: {path}')


def object_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def local_path(job, value):
    if not isinstance(value, str) or not value.strip() or '://' in value:
        raise ValueError(f'Expected existing local path: {value!r}')
    p = Path(value)
    return (p if p.is_absolute() else job / p).resolve()


def resource_paths(value):
    if isinstance(value, dict):
        for k, v in value.items():
            if k in ('path', 'font_path') and isinstance(v, str) and v:
                yield v
            elif k in ('content', 'base_content') and isinstance(v, str) and v.startswith('{'):
                try:
                    yield from resource_paths(json.loads(v))
                except (ValueError, TypeError):
                    pass
            else:
                yield from resource_paths(v)
    elif isinstance(value, list):
        for item in value:
            yield from resource_paths(item)


def caption_data(material):
    content = material.get('content', {})
    return json.loads(content) if isinstance(content, str) else content


def yellow_phrase(material, phrase, all_yellow=False):
    content = caption_data(material)
    text = content['text']
    start = text.find(phrase)
    if start < 0:
        return False
    required = range(len(text)) if all_yellow else range(start, start + len(phrase))
    yellow = set()
    for style in content.get('styles', []):
        fill = style.get('fill', {})
        content = fill.get('content', {})
        solid = content.get('solid', {})
        color = solid.get('color', [])
        alphas = [fill.get('alpha', 1), solid.get('alpha', 1)]
        # Native useLetterColor is a flag, not proof of the actual visible fill.
        is_yellow = (content.get('render_type') == 'solid' and len(color) == 3
                     and all(type(a) in (int, float) and math.isfinite(a) and 0 < a <= 1 for a in alphas)
                     and all(type(c) in (int, float) and math.isfinite(c) for c in color)
                     and .9 <= color[0] <= 1 and .85 <= color[1] <= 1 and .35 <= color[2] <= .7)
        if style.get('useLetterColor') and is_yellow:
            a, b = style['range']
            yellow.update(range(a, b))
    return all(i in yellow for i in required)


def inspect(job):
    issues, fingerprints, event_results = [], {}, []
    def issue(code, message, event_id=None):
        issues.append({'code': code, 'message': message, **({'event_id': event_id} if event_id else {})})
    plan = events_doc = draft = timeline = None
    for name in ('edit-plan.json', 'packaging-events.json', 'draft_content.json'):
        try:
            fingerprints[name] = digest(job / name)
        except OSError as exc:
            issue('INPUT_MISSING', str(exc))
    try:
        plan, events_doc, draft = [load(job / n) for n in ('edit-plan.json', 'packaging-events.json', 'draft_content.json')]
        if not all(isinstance(x, dict) for x in (plan, events_doc, draft)):
            raise GateError('INPUT_INVALID', 'Plan, events and draft roots must be objects')
        timeline = Timeline(plan)
        if events_doc.get('version') != 1 or not isinstance(events_doc['events'], list) or not all(isinstance(e, dict) for e in events_doc['events']):
            raise GateError('PLAN_INVALID', 'Expected packaging events version 1')
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        issue(getattr(exc, 'code', 'INPUT_INVALID'), str(exc))
        timeline = None

    resources = {}
    if isinstance(draft, dict) and isinstance(plan, dict):
        paths = list(resource_paths(draft.get('materials', {})))
        if isinstance(plan.get('source'), dict):
            paths.append(plan['source'].get('path', ''))
        for raw in sorted(set(paths)):
            try:
                p = local_path(job, raw)
                resources[str(p)] = path_hash(p)
            except (ValueError, OSError) as exc:
                resources[raw] = 'missing'
                issue('RESOURCE_MISSING', str(exc))
        try:
            source = local_path(job, plan['source']['path'])
            if resources.get(str(source)) != plan['source']['sha256']:
                issue('SOURCE_CHANGED', 'Source bytes differ from edit-plan source sha256')
        except (ValueError, KeyError, TypeError) as exc:
            issue('PLAN_INVALID', str(exc))
    fingerprints['resources'] = resources
    # A checker change invalidates reviews made under older checking semantics.
    fingerprints['checker'] = {p.name: digest(p) for p in sorted(Path(__file__).parent.glob('*.py'))}
    if timeline is not None:
        try:
            check_native(job, plan, events_doc['events'], draft, timeline, issue, event_results)
        except (KeyError, TypeError, AttributeError, ValueError, IndexError, OverflowError) as exc:
            issue(getattr(exc, 'code', 'DRAFT_INVALID'), str(exc))
    fingerprint = object_hash(fingerprints)
    reviews = {name: {'status': 'unverified'} for name in REVIEW_NAMES}
    try:
        records = load(job / 'review-records.json') if (job / 'review-records.json').exists() else []
        if not isinstance(records, list):
            raise ValueError('Review records must be an array')
        for record in records:
            name = record['check']
            if name not in reviews or record['status'] not in ('pass', 'fail') or not record.get('reviewer') or not record.get('note'):
                raise ValueError('Malformed review record')
            valid = record.get('fingerprint') == fingerprint
            try:
                valid = valid and digest(local_path(job, record['evidence'])) == record['evidence_sha256']
            except (ValueError, OSError, KeyError):
                valid = False
            reviews[name] = {**record, 'status': record['status'] if valid else 'stale'}
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        issue('REVIEW_INVALID', str(exc))
    required = list(REVIEW_NAMES)
    if timeline is not None and not any(e.get('sound') for e in events_doc['events']):
        required.remove('sfx_listening')
    blocked = bool(issues) or any(reviews[n]['status'] == 'fail' for n in required)
    decision = 'blocked' if blocked else ('reviewed-draft' if all(reviews[n]['status'] == 'pass' for n in required) else 'pending-review-draft')
    return {'version': 1, 'fingerprint': fingerprint, 'inputs': fingerprints,
            'machine': {'status': 'fail' if issues else 'pass', 'issues': issues},
            'events': event_results, 'required_reviews': required, 'reviews': reviews,
            'decision': decision, 'scope': 'single-source, normal-speed primary video; structural checks do not prove perceptual quality'}


def check_native(job, plan, events, draft, timeline, issue, event_results):
    if not math.isfinite(float(draft['fps'])) or abs(float(draft['fps']) - float(timeline.fps)) > 0.00001:
        issue('FPS_MISMATCH', 'Draft fps differs from declared fps')
    if any(draft['canvas_config'][k] != plan['canvas'][k] for k in ('width', 'height')):
        issue('CANVAS_MISMATCH', 'Draft canvas differs from source display canvas')
    if abs(draft['duration'] - timeline.duration) > 1:
        issue('TIMELINE_MISMATCH', 'Draft duration differs from retained timeline')
    materials, material_groups = {}, {}
    for group_name, group in draft['materials'].items():
        if isinstance(group, list):
            for m in group:
                if isinstance(m, dict) and 'id' in m:
                    if m['id'] in materials:
                        issue('DUPLICATE_ID', f'Duplicate material {m["id"]}')
                    materials[m['id']] = m
                    material_groups[m['id']] = group_name
    segments, by_type = {}, {}
    for track in draft['tracks']:
        kind = track['type']
        rows = track['segments']
        by_type.setdefault(kind, []).extend(rows)
        if kind not in ('video', 'text', 'audio') and rows:
            issue('UNSUPPORTED_DRAFT', f'Nonempty track {kind} requires its own adapter')
        previous_end = -1
        for seg in rows:
            if seg['id'] in segments:
                issue('DUPLICATE_ID', f'Duplicate segment {seg["id"]}')
            segments[seg['id']] = (kind, seg)
            r = seg['target_timerange']
            if type(r['start']) is not int or type(r['duration']) is not int or r['start'] < 0 or r['duration'] <= 0 or r['start'] + r['duration'] > draft['duration'] + 1:
                issue('TIME_RANGE', f'Invalid segment range {seg["id"]}')
            if r['start'] < previous_end - 1:
                issue('TRACK_OVERLAP', f'Overlap or unsorted segments on {kind}')
            previous_end = r['start'] + r['duration']
            if seg['material_id'] not in materials:
                issue('MATERIAL_MISSING', f'Unknown material {seg["material_id"]}')
            else:
                expected_group = {'video': 'videos', 'audio': 'audios', 'text': 'texts'}.get(kind)
                if expected_group and material_groups[seg['material_id']] != expected_group:
                    issue('MATERIAL_TYPE', f'{kind} segment references wrong material category: {seg["material_id"]}')
                if kind in ('video', 'audio'):
                    try:
                        if not local_path(job, materials[seg['material_id']].get('path')).is_file():
                            raise ValueError('Media path must be a regular file')
                    except (ValueError, OSError) as exc:
                        issue('RESOURCE_MISSING', f'{seg["material_id"]}: {exc}')
            if seg.get('speed', 1) != 1 or seg.get('reverse', False):
                issue('UNSUPPORTED_DRAFT', f'Reverse/speed change on {seg["id"]}')
            for ref in seg.get('extra_material_refs', []):
                if ref not in materials:
                    issue('MATERIAL_MISSING', f'Unknown reference {ref}')
            if kind == 'text' and seg['material_id'] in materials:
                animations = [a for ref in seg.get('extra_material_refs', []) for a in materials.get(ref, {}).get('animations', [])]
                if animations and not yellow_phrase(materials[seg['material_id']], '', all_yellow=True):
                    issue('ANIMATION_ON_WHITE', f'Animated caption includes white text: {seg["id"]}')
                if any(a.get('duration', 0) <= 0 or a['duration'] >= r['duration'] for a in animations) or sum(a['duration'] for a in animations) >= r['duration']:
                    issue('ANIMATION_DURATION', f'No stable reading interval: {seg["id"]}')
    video_tracks = [t for t in draft['tracks'] if t['type'] == 'video' and t['segments']]
    if len(video_tracks) != 1:
        issue('UNSUPPORTED_DRAFT', 'Exactly one primary video track supported')
        return
    video = video_tracks[0]['segments']
    if len(video) != len(timeline.clips):
        issue('TIMELINE_MISMATCH', 'Retained clip count differs from native draft')
    for clip, seg in zip(timeline.clips.values(), video):
        src, dst = seg['source_timerange'], seg['target_timerange']
        expected = (clip['in_us'], clip['out_us'] - clip['in_us'], clip['output_us'])
        if any(abs(a - b) > 1 for a, b in zip((src['start'], src['duration'], dst['start']), expected)) or abs(dst['duration'] - expected[1]) > 1:
            issue('TIMELINE_MISMATCH', f'Native clip differs from {clip["id"]}')
        if seg.get('speed', 1) != 1 or seg.get('reverse', False):
            issue('UNSUPPORTED_DRAFT', 'Reverse/speed edits unsupported')
        material = materials.get(seg['material_id'], {})
        if material.get('path') and local_path(job, material['path']) != local_path(job, plan['source']['path']):
            issue('SOURCE_MISMATCH', f'Unexpected source in {seg["id"]}')
        for group in seg.get('common_keyframes', []):
            if group.get('property_type') != 'KFTypeScaleX':
                issue('UNSUPPORTED_DRAFT', 'Only source-absolute scale-X keyframes supported')
            for k in group['keyframe_list']:
                if not src['start'] <= k['time_offset'] <= src['start'] + src['duration']:
                    issue('KEYFRAME_RANGE', f'Keyframe outside source clip: {seg["id"]}')
    used_sounds, used_captions, ids, zooms = set(), set(), set(), []
    for e in events:
        eid = e['id']
        if not isinstance(eid, str) or not eid or eid in ids:
            issue('DUPLICATE_ID', 'Event IDs must be unique nonempty strings')
        ids.add(eid)
        if not e.get('phrase') or not e.get('reason') or e.get('tier') not in ('primary', 'secondary'):
            issue('EVENT_INVALID', 'Event needs phrase, reason and primary/secondary tier', eid)
        # Mark bindings even when the anchor is invalid, so failures stay legible.
        if e.get('sound'):
            sid = e['sound']['segment_id']
            if sid in used_sounds:
                issue('DUPLICATE_BINDING', 'One sound segment is bound to multiple events', eid)
            used_sounds.add(sid)
        used_captions.add(e['caption_segment_id'])
        try:
            output_us = timeline.at(e['anchor'])
        except GateError as exc:
            issue(exc.code, str(exc), eid)
            continue
        frame = frame_at(output_us, timeline.fps)
        result = {'id': eid, 'phrase': e['phrase'], 'output_frame': frame, 'output_us': output_us}
        try:
            compiled_zoom = compile_zoom(e, timeline)
            if compiled_zoom:
                zooms.append(compiled_zoom)
                result['zoom'] = compiled_zoom
        except GateError as exc:
            issue(exc.code, str(exc), eid)
        caption = segments.get(e['caption_segment_id'])
        if not caption or caption[0] != 'text':
            issue('CAPTION_MISSING', 'Event caption segment missing', eid)
        else:
            cap = caption[1]
            if abs(FractionTime(cap['target_timerange']['start'] - output_us, timeline)) > 1:
                issue('CAPTION_SYNC', 'Caption start differs from anchor by more than one frame', eid)
            if not yellow_phrase(materials.get(cap['material_id'], {}), e['phrase']):
                issue('HIGHLIGHT_MISMATCH', 'Complete event phrase is not yellow in its caption', eid)
            animations = [a for ref in cap.get('extra_material_refs', []) for a in materials.get(ref, {}).get('animations', [])]
            if bool(animations) != e.get('animation', False):
                issue('ANIMATION_MISMATCH', 'Declared animation differs from actual caption', eid)
        if e.get('sound'):
            binding = segments.get(e['sound']['segment_id'])
            if not binding or binding[0] != 'audio':
                issue('SOUND_MISSING', 'Event audio segment missing', eid)
            else:
                sound = binding[1]
                source_range = sound['source_timerange']
                if source_range['start'] < 0 or source_range['duration'] <= 0 or abs(source_range['duration'] - sound['target_timerange']['duration']) > 1:
                    issue('SOUND_RANGE', 'Normal-speed sound source and target durations must agree', eid)
                onset = e['sound']['onset_us']
                if type(onset) is not int or not source_range['start'] <= onset < source_range['start'] + source_range['duration']:
                    issue('SOUND_ONSET', 'Audible onset is not inside retained sound range', eid)
                actual = sound['target_timerange']['start'] + onset - source_range['start']
                error = FractionTime(actual - output_us, timeline)
                result['sound_error_frames'] = error
                result['expected_sound_start_us'] = output_us - onset + source_range['start']
                if abs(error) > 1:
                    issue('SOUND_SYNC', 'Audible onset differs from anchor by more than one frame', eid)
        event_results.append(result)
    for seg in by_type.get('audio', []):
        if seg['id'] not in used_sounds:
            issue('UNTRACKED_SOUND', f'Audio segment has no event binding: {seg["id"]}')
    for seg in by_type.get('text', []):
        material = materials.get(seg['material_id'], {})
        if seg['id'] not in used_captions and any(s.get('useLetterColor') for s in caption_data(material).get('styles', [])):
            issue('UNTRACKED_HIGHLIGHT', f'Yellow caption has no event binding: {seg["id"]}')
    if video:
        check_zoom(video, zooms, timeline, issue)


def FractionTime(us, timeline):
    return float(us * timeline.fps / 1000000)

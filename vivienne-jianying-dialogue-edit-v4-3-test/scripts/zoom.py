"""Frame-by-frame comparison for the explicit source-absolute scale-X adapter."""
import math
from timeline import GateError, frame_at


def compile_zoom(event, timeline):
    zoom = event.get('zoom')
    if not zoom:
        return None
    scale = zoom['scale']
    if type(scale) not in (int, float) or not math.isfinite(scale) or not 1 < scale <= 1.2:
        raise GateError('ZOOM_INVALID', 'Zoom scale must be >1 and <=1.2; framing still requires review')
    if zoom['mode'] not in ('static', 'dynamic'):
        raise GateError('ZOOM_INVALID', 'Expected static or dynamic zoom')
    start = timeline.frame(event['anchor'])
    reset = timeline.frame(zoom['reset'])
    settle = start + (2 if zoom['mode'] == 'dynamic' else 0)
    if reset <= settle:
        raise GateError('ZOOM_INVALID', 'Reset must follow the completed emphasis')
    return {'id': event['id'], 'start_frame': start, 'settle_frame': settle, 'reset_frame': reset, 'scale': scale}


def planned_scale(frame, windows):
    for w in windows:
        if w['start_frame'] <= frame < w['reset_frame']:
            if frame >= w['settle_frame']:
                return w['scale']
            return 1 + (w['scale'] - 1) * (frame - w['start_frame']) / 2
    return 1


def native_scale(segment, source_us):
    scale = segment.get('clip', {}).get('scale', {'x': 1, 'y': 1})
    if abs(scale['x'] - scale['y']) > .00001:
        raise GateError('UNSUPPORTED_DRAFT', 'Nonuniform X/Y scaling needs a separate adapter')
    groups = segment.get('common_keyframes', [])
    if not groups:
        return scale['x']
    if len(groups) != 1 or groups[0]['property_type'] != 'KFTypeScaleX':
        raise GateError('UNSUPPORTED_DRAFT', 'Expected one scale-X keyframe group')
    keys = groups[0]['keyframe_list']
    if not keys:
        raise GateError('ZOOM_INVALID', 'Empty scale keyframes')
    for a, b in zip(keys, keys[1:]):
        if a['time_offset'] >= b['time_offset']:
            raise GateError('ZOOM_INVALID', 'Scale keyframes must be strictly increasing')
    for k in keys:
        if k.get('curveType', 'Line') != 'Line' or k.get('graphID') or len(k['values']) != 1 or not math.isfinite(k['values'][0]):
            raise GateError('UNSUPPORTED_DRAFT', 'Only finite linear scale keyframes supported')
    if source_us <= keys[0]['time_offset']:
        return keys[0]['values'][0]
    for a, b in zip(keys, keys[1:]):
        if source_us <= b['time_offset']:
            progress = float((source_us - a['time_offset']) / (b['time_offset'] - a['time_offset']))
            return a['values'][0] + (b['values'][0] - a['values'][0]) * progress
    return keys[-1]['values'][0]


def check_zoom(video, windows, timeline, issue):
    ordered = sorted(windows, key=lambda w: w['start_frame'])
    for a, b in zip(ordered, ordered[1:]):
        if b['start_frame'] < a['reset_frame']:
            issue('ZOOM_OVERLAP', 'Overlapping zoom windows need an explicit shared semantic event')
            return
    count = math.ceil(timeline.duration * timeline.fps / 1000000)
    if count > 2000000:
        raise GateError('UNSUPPORTED_DRAFT', 'Timeline exceeds the bounded frame-check limit')
    mismatches = []
    index = 0
    for frame in range(count):
        output_us = frame * 1000000 / timeline.fps
        while index + 1 < len(video) and output_us >= video[index]['target_timerange']['start'] + video[index]['target_timerange']['duration']:
            index += 1
        segment = video[index]
        source_us = segment['source_timerange']['start'] + output_us - segment['target_timerange']['start']
        actual, expected = native_scale(segment, source_us), planned_scale(frame, ordered)
        if not math.isfinite(actual) or abs(actual - expected) > .001:
            mismatches.append({'frame': frame, 'expected': expected, 'actual': actual})
            if len(mismatches) == 8:
                break
    if mismatches:
        issue('ZOOM_MISMATCH', f'Native scale differs from declared two-frame rise/hold/reset: {mismatches}')

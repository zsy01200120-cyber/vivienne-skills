"""Local word timestamps; no API key and no audio upload."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('video', nargs='?', type=Path)
    p.add_argument('--edit-dir', type=Path)
    p.add_argument('--model', default=os.environ.get('VIVIENNE_ASR_MODEL', 'small'))
    p.add_argument('--language', default='zh')
    p.add_argument('--download-model', action='store_true', help='Explicitly permit first model download; audio stays local')
    p.add_argument('--doctor', action='store_true')
    a = p.parse_args()
    checks = {'ffmpeg': bool(shutil.which('ffmpeg')), 'ffprobe': bool(shutil.which('ffprobe')), 'faster_whisper': importlib.util.find_spec('faster_whisper') is not None}
    if not all(checks.values()):
        print(json.dumps({'checks': checks, 'ready': False}))
        raise SystemExit(1)
    from faster_whisper import WhisperModel
    try:
        m = WhisperModel(a.model, device='cpu', compute_type='int8', cpu_threads=4, local_files_only=not a.download_model)
    except Exception as e:
        raise SystemExit('Local model unavailable or failed to load: ' + str(e) + '\nUse --model PATH, or explicitly --download-model on first setup.')
    if a.doctor:
        print(json.dumps({'checks': checks, 'model_loaded': True, 'ready': True, 'provider': 'local-faster-whisper'}))
        return
    if not a.video or not a.video.is_file():
        p.error('Provide an existing media file')
    src = a.video.resolve()
    outdir = (a.edit_dir or src.parent / 'edit').resolve() / 'transcripts'
    outdir.mkdir(parents=True, exist_ok=True)
    # Path digest prevents same-name source collisions; content hash invalidates stale cache.
    tag = hashlib.sha256(str(src).encode()).hexdigest()[:8]
    out = outdir / (src.stem + '-' + tag + '.json')
    config = {'sha256': digest(src), 'model': a.model, 'language': a.language, 'schema': 1}
    if out.exists() and json.loads(out.read_text()).get('cache') == config:
        print('cached: ' + str(out))
        return
    segments, info = m.transcribe(str(src), language=a.language, word_timestamps=True, condition_on_previous_text=False, vad_filter=False)
    words, texts = [], []
    for s in segments:
        texts.append(s.text)
        for w in s.words or []:
            if w.end > w.start:
                words.append({'text': w.word, 'start': w.start, 'end': w.end, 'type': 'word'})
    if not words:
        raise SystemExit('No usable speech timestamps; inspect source audio before editing')
    data = {'provider': 'local-faster-whisper', 'source': str(src), 'cache': config, 'language_code': info.language, 'text': ''.join(texts), 'words': words}
    if out.exists():
        import time
        archive = outdir.parent / 'transcript-history'
        archive.mkdir(exist_ok=True)
        out.rename(archive / (out.stem + '-' + str(time.time_ns()) + '.json'))
    temp = out.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    temp.replace(out)
    print(str(out))


if __name__ == '__main__':
    main()

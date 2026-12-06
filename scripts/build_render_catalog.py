#!/usr/bin/env python3
"""Build a local, read-only review index beside a render queue's outputs.

Run with --watch to refresh until the queue ends. Does not import or publish
media. Completed clips receive FFprobe metadata, SHA-256 and a contact sheet.
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import subprocess
import time
from pathlib import Path


def write_json(path, value):
    temporary = path.with_suffix('.writing.json')
    temporary.write_text(json.dumps(value, indent=2))
    temporary.replace(path)


def inspect_movie(folder, provenance):
    movie = folder / 'movie.mp4'
    stat = movie.stat()
    cache = folder / 'review.json'
    if cache.exists():
        previous = json.loads(cache.read_text())
        if previous.get('file_signature') == [stat.st_size, stat.st_mtime_ns]:
            return previous
    probe = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries',
        'format=duration:stream=codec_name,width,height,r_frame_rate',
        '-of', 'json', str(movie)], text=True))
    digest = hashlib.sha256()
    with movie.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    duration = float(probe['format']['duration'])
    # Four evenly spaced frames, with burned-in labels retained.
    subprocess.run([
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(movie),
        '-vf', f'fps=4/{duration},scale=640:-2,tile=2x2',
        '-frames:v', '1', '-q:v', '3', str(folder / 'contact.jpg')], check=True)
    review = {
        'file_signature': [stat.st_size, stat.st_mtime_ns],
        'sha256': digest.hexdigest(), 'bytes': stat.st_size,
        'duration_seconds': duration, 'streams': probe['streams'],
        'expected_duration_seconds': provenance['render']['seconds'],
        'duration_matches': abs(duration - provenance['render']['seconds']) < .1,
        'visual_review': 'pending human/agent inspection',
        'note': 'Metadata and contact sheet are not proof of full decode or scientific validity.'}
    write_json(cache, review)
    return review


def process_matches(pid, script, output):
    """A saved PID can outlive its job or be reused by an unrelated process."""
    try:
        proc = Path(f'/proc/{int(pid)}')
        args = (proc / 'cmdline').read_bytes().decode().strip('\0').split('\0')
        state = (proc / 'stat').read_text().split(') ')[1].split()[0]
        return state != 'Z' and any(Path(arg).name == script for arg in args) and str(output) in args
    except (OSError, ValueError, TypeError, IndexError, UnicodeDecodeError):
        return False


def build(root):
    status = json.loads((root / 'status.json').read_text())
    queue_alive = process_matches(status.get('pid'), 'render_queue.py', root)
    child_alive = bool(status.get('active')) and process_matches(
        status.get('child_pid'), 'render_recorded_planner.py', root / status['active'])
    cards = []
    entries = []
    for job in status['jobs']:
        folder = root / job['id']
        complete = (folder / 'complete.json').exists()
        entry = {'job': job, 'complete': complete}
        title = html.escape(job['id'])
        if complete:
            provenance = json.loads((folder / 'provenance.json').read_text())
            review = inspect_movie(folder, provenance)
            entry.update(provenance=provenance, media=review)
            replay = provenance.get('source_provenance') or {}
            note = 'Recorded settled states with offline forecasts; motion between states is illustrative interpolation.'
            if job['mode'] == 'planning':
                note = 'This clip shows only the first planner decision. ' + note
            if replay.get('replan_matches_record') is False:
                steps = ', '.join(str(i + 1) for i in replay.get('accepted_deviation_phases', []))
                if job['mode'] == 'planning':
                    if 0 in replay.get('accepted_deviation_phases', []):
                        note += ' The offline selection differs from the recorded action for this first decision.'
                    elif steps:
                        note += f' The source flags selection differences only at later steps {steps}, outside this clip.'
                    else:
                        note += ' Consult the source provenance for offline selection differences.'
                else:
                    note += f' Offline selections differ from recorded actions at steps {steps}.'
            if job['episode'] == 'avbd_g7':
                note += ' G7 is outside the latest paper’s G1–G4 simulation evaluation.'
            cards.append(f'''<article><h2>{title}</h2>
<a href="{title}/movie.mp4"><img src="{title}/contact.jpg" alt="Four sampled frames from {title}"></a>
<p>{review['duration_seconds']:.1f} s · {job['width']} × {job['height']} · {review['bytes']/1e6:.1f} MB</p>
<p>{html.escape(note)}</p><p><a href="{title}/movie.mp4">Open movie</a> ·
<a href="{title}/provenance.json">Source provenance</a> · <a href="{title}/review.json">Media metadata</a></p></article>''')
        else:
            progress_path = folder / 'progress.json'
            progress = json.loads(progress_path.read_text()) if progress_path.exists() else {}
            entry['progress'] = progress
            label = f"Checkpoint: {progress['frame']} / {progress['total_frames']} frames" if progress else 'Queued'
            cards.append(f'<article class="pending"><h2>{title}</h2><p>{label}</p></article>')
        entries.append(entry)
    generated = dt.datetime.now(dt.timezone.utc).isoformat()
    data = {'generated_utc': generated, 'queue_status': status,
            'queue_process_exists': queue_alive, 'renderer_process_exists': child_alive, 'entries': entries}
    write_json(root / 'catalog.json', data)
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="60"><title>R-HDLO render review</title><style>
body{margin:0;background:#101b27;color:#e5edf6;font:16px/1.6 system-ui,sans-serif}main{max-width:1200px;margin:auto;padding:32px}
h1{font-size:2.4rem;margin-bottom:8px}h2{font-size:1.1rem;overflow-wrap:anywhere}a{color:#78d9df}img{width:100%;border-radius:8px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:20px}article{background:#1a293b;padding:20px;border-radius:12px}
.pending{opacity:.65}header{margin-bottom:32px}p{margin:10px 0}small{color:#a6b7c8}</style><main><header><h1>R-HDLO render review</h1>'''
    page += f'''<p>Queue: {html.escape(status['state'])} · {sum(e['complete'] for e in entries)} / {len(entries)} clips complete.</p>
<p>Queue process present: {queue_alive}. Renderer process present: {child_alive}.</p>
<p>Deadline: {html.escape(status['deadline_utc'])}. Large masters and frame checkpoints remain local.</p>
<small>Generated {generated}. Review index only; entries are not automatically approved or published.</small></header>
<div class="grid">{''.join(cards)}</div></main></html>'''
    temporary = root / 'index.writing.html'
    temporary.write_text(page)
    temporary.replace(root / 'index.html')
    return status['state'], queue_alive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('queue', type=Path)
    parser.add_argument('--watch', action='store_true')
    args = parser.parse_args()
    while True:
        try:
            state, alive = build(args.queue.resolve())
        except (OSError, json.JSONDecodeError) as error:
            if not args.watch:
                raise
            print(f'Transient read error: {error}', flush=True)
            time.sleep(10)
            continue
        print(f'Catalog refreshed: {state}, process present={alive}', flush=True)
        if not args.watch or state != 'running' or not alive:
            break
        time.sleep(60)


if __name__ == '__main__':
    main()

"""Inspect all source PNGs, then compare all delivered frames with measured source luma."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import os
import struct
import subprocess
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw
import timing as T

QA = Path('out/qa')
SOURCE = Path('out/frames')
WIDTH, HEIGHT = 1920, 1080
COUNT = T.FRAME_END
WORKERS = int(os.environ.get('AUDIT_WORKERS', min(10, os.cpu_count() or 1)))
FIRST_FADE = 1067
RULES = {
    'md1': (1.5, 14, 2.5),
    'pulse': (3, 26, 2.3),
    'mean_step': (1.5, 7, 4),
    'sky_step': (2, 9, 4),
    'tile_step': (18, 100, 2.6),
}


def check_png(blob):
    if not blob.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('missing PNG signature')
    offset, seen, last = 8, set(), None
    data = memoryview(blob)
    while offset < len(data):
        n, kind = struct.unpack_from('>I4s', data, offset)
        offset += 8
        end = offset + n
        if n > 0x7fffffff or end + 4 > len(data):
            raise ValueError(f'truncated {kind!r}')
        if not kind.isalpha() or kind[2] & 32:
            raise ValueError(f'bad chunk name {kind!r}')
        if zlib.crc32(data[offset-4:end]) != struct.unpack_from('>I', data, end)[0]:
            raise ValueError(f'CRC error {kind!r}')
        chunk = data[offset:end]
        if not seen and kind != b'IHDR':
            raise ValueError('header missing')
        if kind == b'IHDR':
            if seen or chunk != struct.pack('>IIBBBBB', WIDTH, HEIGHT, 8, 2, 0, 0, 0):
                raise ValueError('expected one 1920x1080 RGB8 noninterlaced header')
        elif kind == b'PLTE':
            if kind in seen or b'IDAT' in seen or not 0 < n <= 768 or n % 3:
                raise ValueError('invalid palette')
        elif kind == b'IDAT':
            if last != kind and kind in seen:
                raise ValueError('nonconsecutive IDAT')
            if kind not in seen:
                stream = zlib.decompressobj()
                size = 0
                stride = WIDTH*3 + 1
            raw = stream.decompress(chunk, stride*HEIGHT + 1 - size)
            if stream.unused_data or size + len(raw) > stride*HEIGHT:
                raise ValueError('excess compressed image data')
            if any(x > 4 for x in raw[(-size) % stride::stride]):
                raise ValueError('invalid PNG predictor')
            size += len(raw)
        elif kind == b'IEND':
            if n or end + 4 != len(data):
                raise ValueError('invalid IEND or trailing bytes')
            if b'IDAT' not in seen or not stream.eof or size != stride*HEIGHT:
                raise ValueError('incomplete IDAT')
            return
        elif not (kind[0] & 32) or kind in (b'acTL', b'fcTL', b'fdAT'):
            raise ValueError(f'unexpected chunk {kind!r}')
        seen.add(kind)
        last = kind
        offset = end + 4
    raise ValueError('missing IEND')


def measure(y, info):
    # Reduce float luma after conversion. Both stacks remain in full-range code values.
    im = Image.fromarray(y)
    small, thumb = (np.asarray(im.resize(size, Image.Resampling.BOX))
                    for size in [(96, 54), (256, 144)])
    bins = np.bincount(np.rint(y).astype(np.uint8).ravel(), minlength=256)
    percentiles = np.searchsorted(bins.cumsum(), np.array([.001,.01,.05,.5,.95,.99,.999])*y.size)
    info.update(mean=float(y.mean(dtype=np.float64)), std=float(y.std()),
                peak=float(y.max()), darkest=float(y.min()), black=float((y <= 3).mean()),
                pcts=percentiles.tolist(), sky=float(y[:HEIGHT//4].mean()))
    return info, small, thumb


def source_frame(frame):
    blob = (SOURCE / f'frame_{frame:04d}.png').read_bytes()
    check_png(blob)
    with Image.open(BytesIO(blob)) as im:
        im.load()
        if im.mode != 'RGB' or im.size != (WIDTH, HEIGHT):
            raise ValueError('unexpected decoded PNG mode or dimensions')
        info = dict(file_sha256=sha256(blob).hexdigest(), rgb_sha256=sha256(im.tobytes()).hexdigest())
        r, g, b = im.split()
        y = np.asarray(g, dtype=np.float32) * .7152
        y += np.asarray(r, dtype=np.float32) * .2126
        y += np.asarray(b, dtype=np.float32) * .0722
    return measure(y, info)


def decode_frame(raw):
    if len(raw) != HEIGHT * WIDTH:
        raise ValueError(f'decoded {len(raw)} of {HEIGHT * WIDTH} luma samples')
    y = np.frombuffer(raw, np.uint8).reshape(HEIGHT, WIDTH).astype(np.float32)
    y -= 16
    y *= np.float32(255 / 219)
    return measure(y.clip(0, 255, out=y), dict(y_sha256=sha256(raw).hexdigest()))


def read_frames(movie, rows, small, thumbs, failures):
    def collect(jobs):
        for job in wait(jobs, return_when=FIRST_COMPLETED).done:
            i = jobs.pop(job)
            try:
                info, small[i], thumbs[i] = job.result()
                rows[i].update(info)
            except Exception as exc:
                rows[i]['error'] = str(exc)

    jobs = {}
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        if movie:
            cmd = [os.environ.get('FFMPEG','ffmpeg'), '-nostdin', '-v', 'error', '-xerror',
                   '-err_detect','explode','-threads',str(WORKERS),'-i',movie,
                   '-map','0:v:0','-vf','extractplanes=y','-pix_fmt','gray',
                   '-fps_mode','passthrough','-f','rawvideo','pipe:1']
            with subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=WIDTH*HEIGHT) as proc:
                for i in range(COUNT):
                    raw = proc.stdout.read(WIDTH*HEIGHT)
                    jobs[pool.submit(decode_frame, raw)] = i
                    if len(jobs) >= 2*WORKERS:
                        collect(jobs)
                if proc.stdout.read(1):
                    failures.append('extra frames decoded')
                    while proc.stdout.read(WIDTH*HEIGHT):
                        pass
                if proc.wait() != 0:
                    failures.append(f'FFmpeg decode exited {proc.returncode}')
        else:
            expected = {f'frame_{f:04d}.png' for f in range(1,COUNT+1)}
            extra = sorted(p.name for p in SOURCE.glob('*.png') if p.name not in expected)
            if extra:
                failures.append(f'unexpected PNG frames: {extra}')
            for i in range(COUNT):
                jobs[pool.submit(source_frame,i+1)] = i
                if len(jobs) >= 2*WORKERS:
                    collect(jobs)
        while jobs:
            collect(jobs)


def difference(a, b):
    return float(np.abs(a - b).mean())


def temporal(rows, small, thumbs, valid, bad):
    tiles = thumbs.reshape(COUNT,9,16,16,16).mean(axis=(2,4))
    freezes, run = [], 0
    for i, row in enumerate(rows):
        if i < 1 or not valid[i] or not valid[i-1]:
            run = 0
            continue
        for gap in (1,4,16):
            if i >= gap and valid[i-gap]:
                row[f'small_md{gap}'] = difference(small[i], small[i-gap])
                row[f'md{gap}'] = difference(thumbs[i], thumbs[i-gap])
        if i >= 2 and valid[i-2]:
            row['pulse'] = difference(thumbs[i]+thumbs[i-2], 2*thumbs[i-1])
        for key in ('mean','sky'):
            row[key+'_step'] = abs(row[key] - rows[i-1][key])
        changes = np.abs(tiles[i] - tiles[i-1])
        y, x = np.unravel_index(changes.argmax(), changes.shape)
        row['tile_step'] = float(changes[y,x])
        row['tile_xy'] = [int(x), int(y)]
        run = run + 1 if row['md1'] < .035 else 0
        if run >= 4:
            freezes.append([i-3,i+1])
            bad.update(range(i-3,i+2))

    flags = {}
    for key,(floor,cap,factor) in RULES.items():
        values = np.array([r.get(key,np.nan) for r in rows])
        for i in np.flatnonzero(np.isfinite(values)):
            neighbors = np.concatenate((values[max(0,i-12):i],values[i+1:i+13]))
            neighbors = neighbors[np.isfinite(neighbors)]
            if not len(neighbors):
                continue
            median = float(np.median(neighbors))
            mad = float(np.median(np.abs(neighbors - median)))
            limit = min(cap,max(floor,factor*median,median+12*mad))
            if values[i] > limit:
                flags.setdefault(int(i+1),{})[key] = dict(value=float(values[i]),limit=limit,
                                                        median=median,mad=mad)
    return flags, freezes


def review_strips(flags, thumbs, name):
    folder = QA / (name+'_strips')
    folder.mkdir(exist_ok=True)
    for path in folder.glob('strip_*.png'):
        path.unlink()
    for frame, issues in flags.items():
        out = Image.new('L', (5*256,182))
        draw = ImageDraw.Draw(out)
        draw.text((5, 1), f'{name}   {frame:04d}   ' + ', '.join(issues),fill=255)
        for j,f in enumerate(range(frame-2,frame+3)):
            if 1 <= f <= COUNT:
                pic = Image.fromarray(thumbs[f-1]).convert('L')
                out.paste(pic,(j*256,18))
                draw.text((j*256+5,165),str(f),fill=255)
        out.save(folder/f'strip_{frame:04d}.png')


def coverage(rows, thumbs, bad):
    def compare(a, b, floor):
        pair = [rows[f-1] for f in [a,b]]
        invalid = [r['frame'] for r in pair if 'error' in r or r['mean'] <= 5 or r['std'] <= 8]
        mad = None if any('error' in r for r in pair) else difference(thumbs[a-1], thumbs[b-1])
        ok = not invalid and mad is not None and mad > floor
        if not ok:
            # One failed read can affect many coverage pairs. Only request
            # a rerender of both endpoints when the pair itself lacks motion.
            bad.update(invalid or [a,b])
        return dict(pair=[a,b],mad=mad,invalid=invalid,required_above=floor,passed=ok)
    checks = [compare(i,i+30,1) for i in range(61,COUNT,120)]
    phases = [(1,3),(3,5),(1,5),(1,9),(5,9)] + [(i,i+1) for i in range(1,9)]
    for start in (61,91):
        checks.extend(compare(start+120*(a-1),start+120*(b-1),8) for a,b in phases)
    return checks


def run(movie=None):
    QA.mkdir(parents=True, exist_ok=True)
    name = 'decode' if movie else 'source'
    report_path = QA / f'{name}.json'
    small_path = QA / f'{name}_96.npy'
    thumb_path = QA / f'{name}_256.npy'
    retry_path = QA / ('decode_bad.txt' if movie else 'bad.txt')
    for path in (report_path,small_path,thumb_path):
        path.unlink(missing_ok=True)
    reference = None
    if movie:
        reference = np.load(QA/'source_96.npy', allow_pickle=False)
        if reference.shape != (COUNT,54,96) or not np.isfinite(reference).all():
            raise ValueError('incomplete source stack')
    rows = [dict(frame=f, seconds=T.seconds(f), camera_pose=T.camera_pose(T.seconds(f)),
                 altitude=T.altitude(T.seconds(f))) for f in range(1,COUNT+1)]
    small = np.full((COUNT,54,96), np.nan, np.float32)
    thumbs = np.full((COUNT,144,256), np.nan, np.float32)
    failures, duplicates, bad = [], [], set()
    read_frames(movie, rows, small, thumbs, failures)
    valid = []
    by_hash = {}
    for i, row in enumerate(rows):
        f = i + 1
        valid.append('error' not in row)
        if 'error' in row:
            bad.add(f)
            continue
        if movie:
            factor = 1-T.smooth(44.4,T.seconds(COUNT),row['seconds']) if f >= FIRST_FADE else 1
            row['fade'] = factor
            row['source_mae'] = difference(small[i], factor * reference[i])
            if row['source_mae'] > 3:
                row['error'] = 'decoded luma differs from source'
                bad.add(f)
            if f == COUNT and (row['mean'] > 1 or row['peak'] > 4):
                row['error'] = 'final frame is not black'
                bad.add(f)
        if not movie or f < FIRST_FADE:
            if not (2.5 <= row['mean'] <= 253) or row['peak'] <= 3 or row['black'] >= .9999:
                row['error'] = 'blank frame or extreme exposure'
                bad.add(f)
        for key in ('file_sha256','rgb_sha256','y_sha256'):
            if key not in row:
                continue
            first = by_hash.setdefault((key,row[key]),f)
            if first != f:
                duplicates.append(dict(hash=key,pair=[first,f]))
                bad.update((first,f))
    flags, freezes = temporal(rows,small,thumbs,valid,bad)
    checks = coverage(rows,thumbs,bad)
    retry_path.write_text(''.join(f'{f}\n' for f in sorted(bad)))
    report = dict(mode=name, expected=COUNT, measured=sum(valid), failures=failures, bad=sorted(bad),
                  duplicates=duplicates, freezes=freezes, flags=flags, coverage=checks,
                  percentiles=[.1,1,5,50,95,99,99.9], sky='top 25%', tile_xy='zero-based',
                  temporal_resolution=[256,144], reference_resolution=[96,54], thresholds=RULES,
                  frames=rows)
    report_path.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    if all(valid):
        np.save(small_path,small)
        np.save(thumb_path,thumbs)
    review_strips(flags,thumbs,name)
    print(f'{name}: {sum(valid)}/{COUNT} frames measured, {len(bad)} bad, '
          f'{len(flags)} flagged, {len(failures)} stream errors. See {report_path}',flush=True)
    for s in failures:
        print(s, file=sys.stderr)
    return 1 if bad or failures else 0


if __name__ == '__main__':
    sys.exit(run(*sys.argv[1:]))

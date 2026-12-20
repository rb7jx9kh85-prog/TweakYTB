"""Offline media import. Only import material cleared for LAN distribution."""
import argparse
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

p = argparse.ArgumentParser()
p.add_argument('id', choices=['test3130001','test3130002','long3130001','bunny313001'])
p.add_argument('--file', type=Path)
p.add_argument('--height', type=int, choices=[240,360], default=240)
args = p.parse_args()
if args.id=='bunny313001' and not args.file: p.error('Film source requis')
root = Path('media')
root.mkdir(exist_ok=True)
duration = 1202 if args.id.startswith('long') else 12
freq = 660 if args.id.endswith('2') else 440
src = ['-i', str(args.file.resolve())] if args.file else [
    '-f','lavfi','-i',f'testsrc2=size=640x360:rate=24:duration={duration}',
    '-f','lavfi','-i',f'sine=frequency={freq}:duration={duration}']
h = args.height
w = 640 if h == 360 else 426
with TemporaryDirectory(dir=root) as tmp:
    movie = Path(tmp)/(args.id+'.mp4')
    thumb = movie.with_suffix('.jpg')
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error',*src,
        '-map','0:v:0','-map','0:a:0?' if args.file else '1:a:0', '-vf',
        f'fps=24,scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1',
        '-c:v','libx264','-threads','3','-preset','veryfast','-profile:v','baseline',
        '-level','3.0','-pix_fmt','yuv420p','-maxrate','900k','-bufsize','1800k',
        '-g','48','-c:a','aac','-ac','2','-ar','44100','-b:a','96k',
        '-movflags','+faststart',str(movie)], check=True)
    subprocess.run(['ffmpeg','-loglevel','error','-i',str(movie),'-frames:v','1',
                    '-vf','scale=160:90',str(thumb)], check=True)
    seconds = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(movie)]))
    meta = movie.with_suffix('.json')
    meta.write_text(json.dumps(round(seconds)))
    for item in (thumb, meta, movie):
        item.replace(root/item.name)

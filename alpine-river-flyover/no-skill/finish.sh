#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
source env.sh
# Set the VUI tags explicitly even on FFmpeg builds that retain only the matrix.
colour='h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1'
ffmpeg -v error -y -threads 1 -i work/master.mp4 -i work/score.wav -map 0:v:0 -map 1:a:0 -c:v copy -bsf:v "$colour" -c:a aac -b:a 256k -ar 48000 -movflags +faststart -metadata title='FJORD' out/final.mp4
ffmpeg -v error -y -ss 43.45 -threads 5 -i out/final.mp4 -an -filter_threads 2 -vf 'scale=1920:1080:flags=lanczos' -frames:v 1 -q:v 1 -threads 1 out/poster.jpg
ffmpeg -v error -y -threads 6 -i out/final.mp4 -an -filter_threads 2 -vf "select='eq(mod(n,150),75)',scale=480:270:flags=lanczos,tile=4x6" -frames:v 1 -q:v 2 -threads 1 out/contact_sheet.jpg
for kb in 1640 1530; do
    for pass in 1 2; do
        input=(-threads 2 -i work/master.mp4)
        audio=(-an)
        output=(-f null /dev/null)
        if [ "$pass" -eq 2 ]; then
            input+=(-i work/score.wav)
            audio=(-map 0:v:0 -map 1:a:0 -c:a aac -b:a 128k -ar 48000)
            output=(-bsf:v "$colour" -movflags +faststart -metadata title='FJORD' out/final_web.mp4)
        fi
        ffmpeg -v error -y "${input[@]}" -filter_threads 1 -vf 'fps=30,scale=1920:1080:flags=lanczos+accurate_rnd' \
            -c:v libx264 -pix_fmt yuv420p -preset slow -threads 6 -b:v "${kb}k" -x264-params 'lookahead-threads=1:aq-mode=3:aq-strength=0.76' \
            -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
            -pass "$pass" -passlogfile work/fjord "${audio[@]}" "${output[@]}"
        date -u
    done
    if [ "$(stat -c %s out/final_web.mp4)" -le 14000000 ]; then break; fi
done
python src/verify.py out/final.mp4 out/final_web.mp4 | tee logs/check-image.log
python src/check_sound.py out/final.mp4 out/final_web.mp4 | tee logs/check-sound.log
bash inspect.sh out/final.mp4 60 review

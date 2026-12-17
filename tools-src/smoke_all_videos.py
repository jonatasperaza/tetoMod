"""Gera um MP4 de teste para CADA vídeo da Fam (mesma resolução, fps e nº de quadros),
com o nome do clipe escrito na tela, e monta a árvore de pastas para o repak.

uso: python smoke_all_videos.py <pasta_Movie_Fam_extraida> <saida_arvore>
"""
import os, subprocess, sys, glob
import cv2, imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
src, out = sys.argv[1], sys.argv[2]
REL = "PUKEY_GODDESS_SHOT_TRICK/Content/Bacchus/Movie/Fam"
FONT = "C\\:/Windows/Fonts/arialbd.ttf"
n = 0
for f in sorted(glob.glob(os.path.join(src, "**", "*.mp4"), recursive=True)):
    c = cv2.VideoCapture(f)
    frames, fps, w, h = int(c.get(7)), c.get(5) or 24, int(c.get(3)), int(c.get(4))
    c.release()
    name = os.path.splitext(os.path.basename(f))[0]
    dst = os.path.join(out, REL, os.path.relpath(f, src))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    fs = max(20, w // 22)
    vf = (f"drawbox=x='iw*0.1+iw*0.6*t*{fps}/{max(frames,1)}':y=ih*0.62:w=ih*0.15:h=ih*0.15:color=red:t=fill,"
          f"drawtext=fontfile='{FONT}':text='TETO TESTE':fontsize={fs*2}:fontcolor=white:borderw=8:bordercolor=black:x=(w-tw)/2:y=h*0.18,"
          f"drawtext=fontfile='{FONT}':text='{name}':fontsize={fs}:fontcolor=yellow:borderw=6:bordercolor=black:x=(w-tw)/2:y=h*0.40,"
          f"drawtext=fontfile='{FONT}':text='%{{frame_num}}':fontsize={fs}:fontcolor=white:borderw=6:bordercolor=black:x=(w-tw)/2:y=h*0.50")
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", f"color=c=0x00FF00:s={w}x{h}:r={fps}",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                    "-frames:v", str(frames), "-shortest", "-vf", vf,
                    "-c:v", "libx264", "-profile:v", "main", "-pix_fmt", "yuv420p", "-r", str(fps), "-b:v", "3M",
                    "-c:a", "aac", "-b:a", "96k", "-brand", "mp42", "-movflags", "+faststart", dst], check=True)
    n += 1
    print(f"{name}: {w}x{h} {frames}q {fps}fps")
print("total", n)

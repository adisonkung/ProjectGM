"""the song of the title page (made by the user), ready to loop: python3 tools/audio/title_music.py (needs ffmpeg and numpy)
The file repeats a quarter of a second of the song before its start and after its end, so the loop is cut inside it: whatever an encoder
or a browser adds at the edges is never heard. title-music.ts knows ROLL and the length."""
import subprocess as sp,numpy as np,os
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../'); SRC=ROOT+'assets/audio/title/aren-above-the-clouds-loop.ogg'; OUT=ROOT+'public/title/above-the-clouds'; SR=44100; ROLL=.25
a=np.frombuffer(sp.run(['ffmpeg','-v','error','-i',SRC,'-f','f32le','-ac','2','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2); n=round(ROLL*SR)
raw=np.concatenate([a[-n:],a,a[:n]]).tobytes(); inp=['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact']
sp.run(inp+['-c:a','libopus','-b:a','112k',OUT+'.webm'],input=raw,check=True); sp.run(inp+['-c:a','libmp3lame','-b:a','160k',OUT+'.mp3'],input=raw,check=True)
print('loop',len(a)/SR,'s',*[f'{e} {os.path.getsize(OUT+e)//1024} kB' for e in ('.webm','.mp3')])

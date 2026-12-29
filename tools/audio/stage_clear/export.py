"""the chosen stage clear music for the game: python3 tools/audio/stage_clear/export.py (needs ffmpeg) -> public/sfx/victory.webm|mp3
Master: assets/audio/victory/stage-clear.flac, piece 3 of pieces.py. SoundService sets how loud it is."""
import os,subprocess as sp
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../'); I=R+'assets/audio/victory/stage-clear.flac'; O=R+'public/sfx/victory'
BIT=['-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact']
sp.run(['ffmpeg','-v','error','-y','-i',I,*BIT,'-c:a','libopus','-b:a','112k',O+'.webm'],check=True); sp.run(['ffmpeg','-v','error','-y','-i',I,*BIT,'-c:a','libmp3lame','-b:a','160k',O+'.mp3'],check=True)
print(*[f'{e} {os.path.getsize(O+e)//1024} kB' for e in ('.webm','.mp3')])

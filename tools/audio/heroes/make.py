"""Creates sounds with ElevenLabs from the prompts.json of the heroes and the monsters: python3 tools/audio/heroes/make.py <name> [...]
The key is a network secret of the environment (host api.elevenlabs.io, header xi-api-key), it is never in this repository.
A new take replaces assets/audio/<heroes or monsters>/<name>.mp3; every take sounds different."""
import json,os,subprocess as sp,sys
HERE=os.path.dirname(os.path.abspath(__file__)); P={n:(d,p) for d in ('heroes','monsters') for n,p in json.load(open(f'{HERE}/../{d}/prompts.json')).items()}
for n in sys.argv[1:]:
    d,p=P[n]; out=f'{HERE}/../../../assets/audio/{d}/{n}.mp3'; tmp=out+'.new'
    code=sp.run(['curl','-s','-m','70','-o',tmp,'-w','%{http_code}','-X','POST','https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128','-H','Content-Type: application/json','-d',json.dumps(p)],capture_output=True,text=True).stdout
    if code=='200': os.replace(tmp,out)
    else: print(n,code,open(tmp,'rb').read(200)); os.remove(tmp)

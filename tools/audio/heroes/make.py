"""Creates hero sounds with ElevenLabs from prompts.json: python3 tools/audio/heroes/make.py <name> [...]
The key is a network secret of the environment (host api.elevenlabs.io, header xi-api-key), it is never in this repository.
A new take replaces assets/audio/heroes/<name>.mp3; every take sounds different."""
import json,os,subprocess as sp,sys
HERE=os.path.dirname(os.path.abspath(__file__)); P=json.load(open(HERE+'/prompts.json'))
for n in sys.argv[1:]:
    out=f'{HERE}/../../../assets/audio/heroes/{n}.mp3'; tmp=out+'.new'
    code=sp.run(['curl','-s','-m','70','-o',tmp,'-w','%{http_code}','-X','POST','https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128','-H','Content-Type: application/json','-d',json.dumps(P[n])],capture_output=True,text=True).stdout
    if code=='200': os.replace(tmp,out)
    else: print(n,code,open(tmp,'rb').read(200)); os.remove(tmp)

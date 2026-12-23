"""Downloads the CC0 recordings listed in recordings.txt and decodes them to 48 kHz float WAV. usage: fetch_recordings.py RECDIR
Needs curl, ffmpeg and 7z."""
import os,subprocess,sys,time
D=os.path.abspath(sys.argv[1]); H=os.path.dirname(os.path.abspath(__file__)); os.makedirs(D+'/src',exist_ok=True)
run=lambda *a:subprocess.run(a,check=True)
dec=lambda i,o:run('ffmpeg','-v','error','-y','-t','70','-i',i,'-ac','2','-ar','48000','-c:a','pcm_f32le',o)
for l in open(H+'/recordings.txt',encoding='utf8'):
    if l[0]=='#': continue
    p=l.rstrip('\n').split(' | '); f=f'{D}/src/{p[0]}.ogg'
    if not os.path.exists(f): run('curl','-sSfL','-A','curl/8','-m','60','-o',f,p[-1]); time.sleep(.5)
    dec(f,f'{D}/{p[0]}.wav')
z=D+'/src/firearms.7z'; run('curl','-sSfL','-A','curl/8','-C','-','-o',z,'https://opengameart.org/sites/default/files/Prepared%20SFX%20Library.7z'); run('7z','x','-y',f'-o{D}/src/firearms',z)
for g,n in(('Mossberg','N_26P'),('Nova','O_17P')): dec(f'{D}/src/firearms/Prepared SFX Library/{g}/{n}.wav',f'{D}/{g}_{n}.wav')

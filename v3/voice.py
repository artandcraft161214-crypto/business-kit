import asyncio,json,pathlib,subprocess,math,hashlib,shutil
cache=pathlib.Path('.voice-cache')
cache.mkdir(exist_ok=True)
import edge_tts
root=pathlib.Path("v3")
out=pathlib.Path("out/v3")
out.mkdir(parents=True,exist_ok=True)
def run(*args): subprocess.run(args,check=True)
def duration(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(p)]))
async def main():
    scenes=json.loads((root/"story.json").read_text())
    timing=[]
    for i,(line,kind,label) in enumerate(scenes):
        raw=out/f"{i}.mp3"
        key=hashlib.sha256(('hi-IN-MadhurNeural|+8%|'+line).encode()).hexdigest()
        saved=cache/(key+'.mp3')
        for attempt in range(5):
            try:
                if saved.exists():
                    shutil.copyfile(saved,raw)
                else:
                    await asyncio.sleep(5)
                    await asyncio.wait_for(edge_tts.Communicate(line,"hi-IN-MadhurNeural",rate="+8%").save(str(raw)),45)
                if duration(raw)<0.2: raise ValueError("empty clip")
                shutil.copyfile(raw,saved)
                break
            except Exception as e:
                print(e,flush=True)
                raw.unlink(missing_ok=True)
                saved.unlink(missing_ok=True)
                await asyncio.sleep(15*(attempt+1))
        else:
            raise RuntimeError(f"Neural voice unavailable for scene {i}; refusing robotic fallback")
        clean=out/f"{i}-clean.wav"
        run("ffmpeg","-y","-i",str(raw),"-af","silenceremove=start_periods=1:start_duration=0.05:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_duration=0.1:start_threshold=-45dB,areverse","-ar","48000","-ac","1",str(clean))
        frames=math.ceil((duration(clean)+0.22)*30)
        wav=out/f"{i}.wav"
        run("ffmpeg","-y","-i",str(clean),"-af","apad","-t",str(frames/30),str(wav))
        timing.append({"kind":kind,"label":label,"line":line,"frames":frames})
    (root/"timing.json").write_text(json.dumps({"scenes":timing},ensure_ascii=False))
    manifest=out/"list.txt"
    manifest.write_text("".join(f"file '{i}.wav'\n" for i in range(len(scenes))))
    run("ffmpeg","-y","-f","concat","-safe","0","-i",str(manifest),"-c:a","pcm_s16le",str(out/"voice.wav"))
asyncio.run(main())

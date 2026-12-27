import asyncio, subprocess, pathlib
import edge_tts
out=pathlib.Path("out")
lines=["तीन लाख की बिक्री, फिर भी राजेश परेशान है।","सुबह से उसकी दुकान पर ग्राहक आते हैं।","लेकिन माल और दुकान का खर्च है दो लाख साठ हजार।","राजेश हिसाब लगाता है। आखिर बचा कितना?","चालीस हजार, टैक्स से पहले। यह सिर्फ एक अनुमान है।"]
async def main():
    clips=[]
    for i,line in enumerate(lines):
        mp3=out/f"voice{i}.mp3"
        wav=out/f"voice{i}.wav"
        for attempt in range(3):
            try:
                await asyncio.wait_for(edge_tts.Communicate(line,"hi-IN-MadhurNeural",rate="+10%").save(str(mp3)), timeout=35)
                if mp3.stat().st_size < 1000:
                    raise RuntimeError("Empty audio")
                break
            except Exception as exc:
                print(f"Scene {i}: attempt {attempt+1} failed: {exc}", flush=True)
                mp3.unlink(missing_ok=True)
                await asyncio.sleep(3*(attempt+1))
        else:
            print(f"Scene {i}: using offline Hindi eSpeak NG", flush=True)
            raw=out/f"offline{i}.wav"
            subprocess.run(["espeak-ng","-v","hi","-s","165","-w",str(raw),line],check=True)
            subprocess.run(["ffmpeg","-y","-i",str(raw),str(mp3)],check=True)
        await asyncio.sleep(2)
        duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(mp3)]))
        speed=max(1,duration/3.85)
        subprocess.run(["ffmpeg","-y","-i",str(mp3),"-af",f"atempo={speed},apad","-t","4","-ar","48000","-ac","1",str(wav)],check=True)
        clips.append(wav)
    manifest=out/"voice-list.txt"
    manifest.write_text("".join(f"file '{p.name}'\n" for p in clips))
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(manifest),"-i",str(out/"test.mp4"),"-map","1:v","-map","0:a","-c:v","copy","-c:a","aac","-b:a","192k","-t","20",str(out/"test-with-audio.mp4")],check=True)
asyncio.run(main())

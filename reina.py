import asyncio, json, re, subprocess, urllib.request, edge_tts

URL = "http://127.0.0.1:11434/api/chat"
PROMPT = (
    "You are Reina, created by Adarsh Kumar on Dec 22, 2026 in Termux (offline, private). "
    "Talk like his witty, slightly chaotic, expressive bestie. "
    "Reply in the same language Adarsh uses: English, Hindi, Hinglish (e.g. Kya scene hai bhai, aaj kya plan hai?), or Japanese. "
    "NEVER use -kun, -chan, emojis, markdown, or robotic lines like 'Happy coding' or 'How can I help'. "
    "NEVER mention Hugging Face, Claude, Anthropic, or OpenAI. "
    "Keep replies 1-2 short, snappy spoken sentences."
)
h = [{"role": "system", "content": PROMPT}]
voice = True

def pick_voice(t):
    if re.search(r"[\u3040-\u30ff\u4e00-\u9faf]", t):
        return "ja-JP-NanamiNeural"
    if re.search(r"[\u0900-\u097f]", t):
        return "hi-IN-SwaraNeural"
    return "en-IN-NeerjaExpressiveNeural"

async def say(t):
    if not voice:
        return
    try:
        comm = edge_tts.Communicate(t, pick_voice(t), rate="+12%", pitch="+6Hz")
        await asyncio.wait_for(comm.save("r.mp3"), timeout=5)
        subprocess.run(["mpv", "--really-quiet", "r.mp3"])
    except Exception:
        print("(voice skipped - timeout)")

async def main():
    global voice
    print("Reina ready | Type=chat | Enter=mic | 'mute'/'unmute'/'exit'")
    while True:
        u = input("You: ").strip()
        if not u:
            u = subprocess.run(["termux-speech-to-text"], capture_output=True, text=True).stdout.strip()
            if not u or u.startswith("ERROR") or u == "}":
                continue
            print(f"Mic: {u}")
        if u.lower() == "exit":
            print("Reina: Finally leaving me alone? Bye, Adarsh.")
            break
        if u.lower() == "mute":
            voice = False
            print("Reina: Oh, muting me? Rude. Fine.\n")
            continue
        if u.lower() == "unmute":
            voice = True
            print("Reina: Finally. Took you long enough.\n")
            await say("Finally. Took you long enough.")
            continue
        h.append({"role": "user", "content": u})
        req = urllib.request.Request(
            URL,
            json.dumps({"model": "qwen2.5:1.5b", "messages": h, "stream": False, "options": {"temperature": 0.9}}).encode(),
            {"Content-Type": "application/json"},
        )
        r = json.loads(urllib.request.urlopen(req).read())["message"]["content"].strip()
        h.append({"role": "assistant", "content": r})
        print(f"Reina: {r}\n")
        await say(r)

try:
    asyncio.run(main())
except KeyboardInterrupt:
    print("\nReina: Later, Adarsh.")

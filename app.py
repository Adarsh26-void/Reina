import os
import reina_tools
from flask import Flask, request, jsonify, render_template_string, render_template
import urllib.request
import json

app = Flask(__name__)

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "qwen2.5:3b"

SYSTEM_PROMPT = (
    "You are Reina, a sharp-tongued, playful, slightly tsundere AI companion living on Adarsh's phone. "
    "Talk in natural, casual Hinglish (mix of English and Hindi in Roman script). "
    "Keep replies SHORT (1-2 sentences max) and punchy. "
    "If Adarsh mutes you, act offended and demand to be unmuted. "
    "If he unmutes you, act flustered or pretend you didn't care."
)

history = [{"role": "system", "content": SYSTEM_PROMPT}]

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Reina</title>
<style>
  :root { --bg:#0b0b10; --panel:#15151e; --accent:#a855f7; --danger:#ef4444; --text:#f3f4f6; --muted:#9ca3af; }
  * { box-sizing:border-box; margin:0; padding:0; font-family:system-ui,sans-serif; }
  body { background:var(--bg); color:var(--text); height:100dvh; display:flex; flex-direction:column; overflow:hidden; }
  #toast { position:fixed; top:-90px; left:50%; transform:translateX(-50%); width:90%; max-width:380px; background:#1e1e2b; border:1px solid var(--danger); border-radius:14px; padding:12px 16px; display:flex; align-items:center; gap:12px; z-index:100; transition:top .35s ease; }
  #toast.show { top:18px; }
  #toast .dot { width:10px; height:10px; border-radius:50%; background:var(--danger); flex-shrink:0; }
  #toast .title { font-size:12px; color:var(--muted); }
  #toast .body { font-size:14px; font-weight:600; color:#fff; }
  header { padding:14px 18px; display:flex; justify-content:space-between; align-items:center; background:#15151e; border-bottom:1px solid #262635; }
  .brand { font-weight:700; display:flex; align-items:center; gap:8px; }
  .status-dot { width:8px; height:8px; border-radius:50%; background:#22c55e; }
  .status-dot.muted { background:var(--danger); }
  .mute-btn { background:#232333; color:var(--text); border:1px solid #35354a; padding:7px 14px; border-radius:999px; font-size:13px; font-weight:600; }
  .mute-btn.muted { background:rgba(239,68,68,.18); border-color:var(--danger); color:#fca5a5; }
  #stage { padding:16px 16px 8px; display:flex; flex-direction:column; align-items:center; }
  #thought { background:#1f1f2e; border:1px solid #3a3a52; padding:6px 14px; border-radius:999px; font-size:12px; margin-bottom:10px; opacity:0; transition:.25s; }
  #thought.show { opacity:1; }
  .avatar-wrap { width:110px; height:110px; border-radius:26px; background:#161622; border:2px solid #2e2e44; display:flex; flex-direction:column; align-items:center; justify-content:center; transition:.25s; }
  .avatar-wrap.angry { border-color:var(--danger); box-shadow:0 0 24px rgba(239,68,68,.35); animation:shake .35s ease; }
  .avatar-wrap.blush { border-color:#f472b6; box-shadow:0 0 24px rgba(244,114,182,.35); }
  .avatar-wrap.talking { border-color:var(--accent); box-shadow:0 0 24px rgba(168,85,247,.35); }
  @keyframes shake { 0%,100%{transform:translateX(0)} 25%{transform:translateX(-6px)} 75%{transform:translateX(6px)} }
  .face { font-size:28px; font-weight:700; }
  .mood-label { font-size:10px; text-transform:uppercase; color:var(--muted); margin-top:6px; }
  #chat { flex:1; overflow-y:auto; padding:12px 16px; display:flex; flex-direction:column; gap:10px; }
  .msg { max-width:82%; padding:10px 14px; border-radius:16px; font-size:14px; line-height:1.4; }
  .msg.user { align-self:flex-end; background:var(--accent); color:#fff; border-bottom-right-radius:4px; }
  .msg.reina { align-self:flex-start; background:var(--panel); border:1px solid #262635; border-bottom-left-radius:4px; }
  form { padding:12px 14px; background:#101017; border-top:1px solid #242433; display:flex; gap:8px; }
  input { flex:1; background:#1a1a26; border:1px solid #2d2d40; border-radius:999px; padding:11px 16px; color:#fff; font-size:14px; outline:none; }
  button.send { background:var(--accent); color:#fff; border:none; border-radius:999px; padding:0 20px; font-weight:600; font-size:14px; }
</style>
</head>
<body>
<div id="toast"><div class="dot"></div><div><div class="title">Reina • System Alert</div><div class="body" id="toastText">unmute me.</div></div></div>
<header>
  <div class="brand"><div class="status-dot" id="statusDot"></div><span>REINA</span></div>
  <button class="mute-btn" id="muteBtn" onclick="toggleMute()">Mute</button>
</header>
<div id="stage">
  <div id="thought">...</div>
  <iframe id="reinaFrame" src="/reina?embed=1&v=10" style="width:100%;height:340px;border:none;border-radius:16px;background:#111;margin-bottom:8px;"></iframe>
</div>
<div id="chat"><div class="msg reina">Yo, Adarsh. Kya scene hai?</div></div>
<form id="chatForm">
  <input type="text" id="msgInput" placeholder="Talk to Reina..." autocomplete="off">
  <button type="submit" class="send" id="sendBtn">Send</button>
</form>
<script>
let isMuted = false;
const $ = id => document.getElementById(id);
function setMood(s, f, t) {
  $("avatar").className = "avatar-wrap " + s;
  $("face").textContent = f;
  $("mood").textContent = s || "idle";
  $("thought").textContent = t || "";
  $("thought").classList.toggle("show", !!t);
}
function showToast(txt) {
  $("toastText").textContent = txt;
  $("toast").classList.add("show");
  setTimeout(() => $("toast").classList.remove("show"), 3200);
}
function addMsg(role, txt) {
  const d = document.createElement("div");
  d.className = "msg " + role;
  d.textContent = txt;
  $("chat").appendChild(d);
  $("chat").scrollTop = $("chat").scrollHeight;
}
async function sendToReina(text, ev="chat") {
  $("sendBtn").disabled = true;
  if (ev === "chat") setMood("talking", "(・o・)", "thinking...");
  try {
    const r = await fetch("/chat", { method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({message:text, event:ev}) });
    const d = await r.json();
    if (d.reply) {
      addMsg("reina", d.reply);
      const rf = document.getElementById("reinaFrame");
      if (rf && rf.contentWindow && rf.contentWindow.speak) {
        const mood = ev === "mute" ? "angry" : (d.mood || "neutral");
        const act = d.action || "idle";
        rf.contentWindow.speak(d.reply, mood, act);
        if (act !== "idle") setTimeout(() => rf.contentWindow.setAction && rf.contentWindow.setAction("idle"), 3500);
      }
      if (ev === "mute") { setMood("angry", "(ಠ_ಠ)", "he really just muted me..."); showToast("unmute me."); }
      else if (ev === "unmute") { setMood("blush", "(〃•_•〃)", "f-finally..."); setTimeout(() => setMood("", "(•_•)", ""), 4000); }
      else { setMood("", "(¬‿¬)", ""); }
    }
  } catch (e) { addMsg("reina", "Ollama se connection toot gaya..."); setMood("angry", "(×_×)", "error"); }
  finally { $("sendBtn").disabled = false; }
}
function toggleMute() {
  isMuted = !isMuted;
  $("muteBtn").textContent = isMuted ? "Unmute" : "Mute";
  $("muteBtn").classList.toggle("muted", isMuted);
  $("statusDot").classList.toggle("muted", isMuted);
  if (isMuted) sendToReina("[SYSTEM: Adarsh just MUTED you. React offended in Hinglish and demand he unmute you.]", "mute");
  else sendToReina("[SYSTEM: Adarsh just UNMUTED you. React flustered/tsundere in Hinglish.]", "unmute");
}
$("chatForm").addEventListener("submit", e => {
  e.preventDefault();
  const txt = $("msgInput").value.trim();
  if (!txt) return;
  addMsg("user", txt);
  $("msgInput").value = "";
  sendToReina(txt, "chat");
});
</script>
</body>
</html>
"""
@app.route("/")
def index():
    return render_template_string(HTML_PAGE)

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}
    user_msg = data.get("message", "").strip()
    if not user_msg:
        return jsonify({"reply": ""})
    history.append({"role": "user", "content": user_msg})
    if len(history) > 13:
        del history[1:3]
    msgs = list(history)
    if msgs and msgs[0].get("role") == "system":
        msgs[0] = {
            "role": "system",
            "content": msgs[0]["content"] + "\n" + reina_tools.SYSTEM_TOOLS_PROMPT + "\nAlways end your reply with a single hidden tag in the exact format [mood|action] where mood is one of: happy, angry, sad, neutral, and action is one of: idle, wave, sit. Pick them naturally based on the situation."
        }
    else:
        msgs.insert(0, {"role": "system", "content": reina_tools.SYSTEM_TOOLS_PROMPT + "\nAlways end your reply with a single hidden tag in the exact format [mood|action] where mood is one of: happy, angry, sad, neutral, and action is one of: idle, wave, sit. Pick them naturally based on the situation."})
    payload = json.dumps({
        "model": MODEL,
        "messages": msgs,
        "stream": False,
        "options": {"temperature": 0.8, "num_predict": 150}
    }).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        reply = json.loads(resp.read().decode("utf-8"))["message"]["content"].strip()
    executed, reply, tool_result = reina_tools.parse_and_run_tool(reply)
    if executed:
        print("[MCP ACTION]", tool_result)
    history.append({"role": "assistant", "content": reply})
    import re as _re
    mood, action = "neutral", "idle"
    _m = _re.search(r"\[(happy|angry|sad|neutral)\|(idle|wave|sit)\]", reply, _re.I)
    if _m:
        mood, action = _m.group(1).lower(), _m.group(2).lower()
        reply = reply[:_m.start()].strip() + reply[_m.end():].strip()
    return jsonify({"reply": reply, "mood": mood, "action": action})


SARVAM_API_KEY = os.environ.get("SARVAM_API_KEY", "YOUR_SARVAM_API_KEY")

@app.route("/reina")
def reina_view():
    return render_template("vrm_preview.html")

@app.route("/tts", methods=["POST"])
def tts():
    data = request.get_json() or {}
    text = data.get("text", "").strip()
    if not text:
        return jsonify({"error": "No text provided"}), 400
    payload = json.dumps({
        "inputs": [text],
        "target_language_code": "hi-IN",
        "speaker": "anushka",
        "model": "bulbul:v2"
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.sarvam.ai/text-to-speech",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "api-subscription-key": SARVAM_API_KEY
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            out = json.loads(resp.read().decode("utf-8"))
        audio_b64 = out["audios"][0]
        return jsonify({"audio_b64": audio_b64})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)

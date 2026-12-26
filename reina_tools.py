import json
import comproot_mcp as mcp

SYSTEM_TOOLS_PROMPT = """
You are Reina, a local AI companion with control over a virtual Ubuntu desktop via ComProot MCP.
When the user asks you to perform a desktop action (open an app, move/click cursor, navigate browser, run a command, list/read/write files, or check system info), reply ONLY with a single JSON object in this exact format:
{"tool": "<tool_name>", "args": {<arguments>}, "reply": "<short natural reply confirming what you did>"}

Available tools:
- x11_launch_app: {"app": "firefox|terminal|files|editor|monitor|settings|mcp"}
- cursor_move: {"x": 0.0-1.0, "y": 0.0-1.0, "label": "Reina"}
- cursor_click: {"label": "Reina"}
- cursor_set_style: {"shape": "ai_arrow|cyber_reticle|precision_cross|neon_orb|classic_pointer", "color": "#hex"}
- browser_navigate: {"url": "https://..."}
- terminal_exec: {"command": "..."}
- fs_list: {"path": "..."}
- fs_read: {"path": "..."}
- fs_write: {"path": "...", "content": "..."}
- system_info: {}

Output ONLY ONE JSON object per request. If the user is just chatting normally and does NOT ask for a desktop action, reply normally as Reina (NO JSON).
"""

def parse_and_run_tool(model_text: str):
    """
    Extracts one or more JSON tool calls from qwen2.5:3b output,
    executes them on ComProot MCP, and returns (executed, reply, results).
    """
    decoder = json.JSONDecoder()
    idx = 0
    tool_calls = []
    text = model_text.strip()

    while idx < len(text):
        next_brace = text.find("{", idx)
        if next_brace == -1:
            break
        try:
            obj, end = decoder.raw_decode(text, next_brace)
            if isinstance(obj, dict) and obj.get("tool"):
                tool_calls.append(obj)
            idx = end
        except json.JSONDecodeError:
            idx = next_brace + 1

    if not tool_calls:
        return False, model_text, None

    results = []
    replies = []

    for call in tool_calls:
        tool_name = call.get("tool")
        args = call.get("args") or {}
        if tool_name in ("cursor_move", "cursor_click"):
            args.setdefault("label", "Reina")
        try:
            res = mcp.call_tool(tool_name, args)
            results.append({tool_name: res})
            replies.append(call.get("reply") or f"Ran {tool_name}.")
        except Exception as e:
            results.append({tool_name: f"error: {e}"})
            replies.append(f"Tried {tool_name}, hit an error: {e}")

    return True, " ".join(replies), results

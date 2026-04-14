"""
Static HTML pages served directly by FastAPI (no Gradio overhead).
"""
import base64
from pathlib import Path
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()

SCREENSHOTS_DIR = Path(__file__).parent.parent / "screenshots"

NAV = """
<nav style="display:flex;gap:12px;align-items:center;padding:12px 24px;
            background:#fff;border-bottom:1px solid #e5e7eb;margin-bottom:24px;">
  <span style="font-weight:700;font-size:16px;color:#111;">Stock Agent</span>
  <a href="/ui/" style="color:#6366f1;text-decoration:none;font-size:14px;
     padding:2px 10px;border:1px solid #6366f1;border-radius:6px;">Chat UI</a>
  <a href="/langfuse" style="color:#6366f1;text-decoration:none;font-size:14px;
     padding:2px 10px;border:1px solid #6366f1;border-radius:6px;">Observability</a>
  <a href="/screenshots" style="color:#6366f1;text-decoration:none;font-size:14px;
     padding:2px 10px;border:1px solid #6366f1;border-radius:6px;">Screenshots</a>
</nav>
"""

PAGE_STYLE = """
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  body{font-family:system-ui,sans-serif;margin:0;background:#f9fafb;color:#111;}
  .content{max-width:900px;margin:0 auto;padding:0 24px 48px;}
  h1{font-size:24px;margin-bottom:8px;}
  p{line-height:1.6;color:#374151;}
  img{max-width:100%;border:1px solid #e5e7eb;border-radius:8px;}
</style>
"""


@router.get("/langfuse", response_class=HTMLResponse)
async def langfuse_page():
    from agent.config import config
    from agent.observability import is_langfuse_enabled
    host = config.langfuse_host or "https://cloud.langfuse.com"
    enabled = is_langfuse_enabled()

    if enabled:
        body = f"""
        <p>Langfuse is <strong>enabled</strong>.
        Every query in the Chat generates a trace you can inspect below.</p>
        <div style="text-align:center;margin:32px 0;">
          <a href="{host}" target="_blank"
             style="background:#6366f1;color:#fff;padding:14px 32px;border-radius:8px;
                    text-decoration:none;font-size:16px;font-weight:600;">
            Open Langfuse Dashboard ↗
          </a>
        </div>
        <hr style="border:none;border-top:1px solid #e5e7eb;margin:32px 0;">
        <h2 style="font-size:18px;">How to view a trace</h2>
        <ol style="line-height:1.9;">
          <li>Go to <a href="/ui/">Chat UI</a> and send a question.</li>
          <li>After the answer, a <em>trace link</em> appears on the right panel.</li>
          <li>Click the link to open that specific trace in Langfuse.</li>
          <li>Or open the dashboard above to browse all traces.</li>
        </ol>
        <p style="color:#6b7280;font-size:13px;">Host: <code>{host}</code></p>
        """
    else:
        body = """
        <p>Langfuse is <strong>not configured</strong>.
        Add these to your <code>.env</code> to enable tracing:</p>
        <pre style="background:#f3f4f6;padding:16px;border-radius:8px;overflow:auto;">
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com</pre>
        <p>Get free keys at
        <a href="https://cloud.langfuse.com" target="_blank">cloud.langfuse.com</a>.</p>
        """

    return f"""<!DOCTYPE html><html><head>{PAGE_STYLE}<title>Observability</title></head>
<body>{NAV}<div class="content"><h1>Langfuse Observability</h1>{body}</div></body></html>"""


@router.get("/screenshots", response_class=HTMLResponse)
async def screenshots_page():
    exts = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
    items_html = ""

    if SCREENSHOTS_DIR.exists():
        files = sorted(p for p in SCREENSHOTS_DIR.iterdir() if p.suffix.lower() in exts)
        for f in files:
            label = f.stem.replace("_", " ").title()
            with open(f, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode()
            mime = "jpeg" if f.suffix.lower() == ".jpg" else f.suffix.lstrip(".").lower()
            items_html += f"""
            <div style="margin-bottom:40px;">
              <p style="font-weight:600;font-size:15px;margin-bottom:10px;">{label}</p>
              <img src="data:image/{mime};base64,{b64}" alt="{label}" />
            </div>"""

    if not items_html:
        items_html = "<p style='color:#6b7280'>No screenshots found in the screenshots/ folder.</p>"

    return f"""<!DOCTYPE html><html><head>{PAGE_STYLE}<title>Screenshots</title></head>
<body>{NAV}<div class="content"><h1>Project Evidence</h1>
<p>Screenshots showing Cognito authentication and Langfuse traces.</p>
{items_html}</div></body></html>"""

"""
Gradio chat interface for the Stock Agent.
Mounted at /ui in the FastAPI app.
"""
import asyncio
import os
import gradio as gr
from agent.observability import trace_agent_execution, get_trace_url, is_langfuse_enabled
from agent.config import config

EXAMPLE_QUERIES = [
    "What is the stock price for Amazon right now?",
    "What were Amazon's Q3 2025 earnings?",
    "What were Amazon's Q2 2025 earnings?",
    "What is Amazon's AWS revenue growth?",
    "I'm researching AMZN — give me the current price and info about their AI business",
    "Show me AMZN historical price for the last month",
]


async def _run_with_trace(query: str) -> tuple[str, str]:
    """Run agent through the Langfuse trace wrapper. Returns (answer, trace_url)."""
    final_state = None
    async for event in trace_agent_execution(query, stream=True):
        final_state = event

    if not final_state:
        return "No response from agent.", ""

    messages = final_state.get("messages", [])
    answer = "No answer found."
    for msg in reversed(messages):
        if hasattr(msg, "content") and msg.content and getattr(msg, "type", "") != "tool":
            answer = msg.content
            break

    trace_url = get_trace_url() or ""
    return answer, trace_url


def chat(message: str, history: list) -> tuple[str, str]:
    """Gradio chat handler — returns (answer, trace_url)."""
    if not message.strip():
        return "", ""
    try:
        answer, trace_url = asyncio.run(_run_with_trace(message))
        return answer, trace_url
    except Exception as e:
        return f"Error: {e}", ""


def build_gradio_app() -> gr.Blocks:
    langfuse_host = config.langfuse_host or "https://cloud.langfuse.com"

    with gr.Blocks(title="Stock Agent") as demo:

        with gr.Tabs():

            # ── Tab 1: Chat ──────────────────────────────────────────────
            with gr.Tab("Chat"):
                gr.Markdown(
                    """
                    # Stock Agent
                    AI-powered stock analysis using Amazon Bedrock + LangGraph ReAct.
                    Ask about **real-time prices**, **historical data**, or **Amazon financial reports**.
                    """
                )

                trace_url_state = gr.State("")

                with gr.Row():
                    with gr.Column(scale=4):
                        chatbot = gr.Chatbot(height=450, label="Stock Agent")
                    with gr.Column(scale=1):
                        trace_box = gr.Markdown("*No trace yet*", label="Last Langfuse trace")

                with gr.Row():
                    textbox = gr.Textbox(
                        placeholder="e.g. What is the stock price for Amazon right now?",
                        label="Your question",
                        scale=5,
                    )
                    send_btn = gr.Button("Ask", variant="primary", scale=1)

                gr.Examples(examples=EXAMPLE_QUERIES, inputs=textbox)

                def respond(message, history, trace_url):
                    answer, new_trace_url = chat(message, history)
                    history = history or []
                    history.append({"role": "user", "content": message})
                    history.append({"role": "assistant", "content": answer})

                    if new_trace_url:
                        trace_md = f"[View trace]({new_trace_url})\n\n`{new_trace_url}`"
                    elif is_langfuse_enabled():
                        trace_md = "*Trace not available*"
                    else:
                        trace_md = "*Langfuse not configured*"

                    return history, "", trace_md, new_trace_url

                send_btn.click(
                    respond,
                    inputs=[textbox, chatbot, trace_url_state],
                    outputs=[chatbot, textbox, trace_box, trace_url_state],
                )
                textbox.submit(
                    respond,
                    inputs=[textbox, chatbot, trace_url_state],
                    outputs=[chatbot, textbox, trace_box, trace_url_state],
                )

                gr.Markdown(
                    "---\n**Sources:** Amazon 2024 Annual Report · Q2 2025 Earnings · Q3 2025 Earnings · yfinance"
                )

            # ── Tab 2: Langfuse ──────────────────────────────────────────
            with gr.Tab("Observability (Langfuse)"):
                gr.Markdown("## Langfuse Observability")

                if is_langfuse_enabled():
                    gr.HTML(
                        f"""
                        <div style="font-family:sans-serif; padding: 8px 0;">
                          <p>Langfuse is <strong>enabled</strong>. Each query in the Chat tab
                          generates a trace you can inspect in the dashboard.</p>
                          <div style="margin: 24px 0; text-align:center;">
                            <a href="{langfuse_host}" target="_blank"
                               style="background:#6366f1;color:white;padding:14px 32px;
                                      border-radius:8px;text-decoration:none;font-size:16px;
                                      font-weight:600;">
                              Open Langfuse Dashboard ↗
                            </a>
                          </div>
                          <hr style="border:none;border-top:1px solid #e5e7eb; margin:24px 0;">
                          <h3 style="margin-bottom:8px;">How to view a trace</h3>
                          <ol style="line-height:1.8;">
                            <li>Go to the <strong>Chat</strong> tab and send a question.</li>
                            <li>After the response, a <em>trace link</em> appears on the right panel.</li>
                            <li>Click the link to open that specific trace in Langfuse.</li>
                            <li>Or open the dashboard above to browse all traces.</li>
                          </ol>
                          <p style="margin-top:16px; color:#6b7280; font-size:13px;">
                            Host: <code>{langfuse_host}</code>
                          </p>
                        </div>
                        """
                    )
                else:
                    gr.Markdown(
                        """
                        Langfuse is **not configured**. Set these in your `.env` to enable tracing:
                        ```
                        LANGFUSE_PUBLIC_KEY=pk-lf-...
                        LANGFUSE_SECRET_KEY=sk-lf-...
                        LANGFUSE_HOST=https://cloud.langfuse.com
                        ```
                        Get free keys at [cloud.langfuse.com](https://cloud.langfuse.com).
                        """
                    )

    return demo

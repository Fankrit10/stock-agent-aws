"""
Gradio chat interface for the Stock Agent.
Mounted at /ui in the FastAPI app.
"""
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


async def respond(message, history, trace_url):
    if not message.strip():
        return history, "", "*No trace yet*", trace_url

    answer = "No answer found."
    new_trace_url = ""
    try:
        final_state = None
        async for event in trace_agent_execution(message, stream=True):
            final_state = event
        if final_state:
            for msg in reversed(final_state.get("messages", [])):
                if hasattr(msg, "content") and msg.content and getattr(msg, "type", "") != "tool":
                    answer = msg.content
                    break
        new_trace_url = get_trace_url() or ""
    except Exception as e:
        answer = f"Error: {e}"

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


def build_gradio_app() -> gr.Blocks:
    langfuse_host = config.langfuse_host or "https://cloud.langfuse.com"

    with gr.Blocks(title="Stock Agent") as demo:
        gr.HTML(
            """
            <div style="display:flex;gap:12px;padding:8px 0 4px;border-bottom:1px solid #e5e7eb;margin-bottom:16px;">
              <span style="font-weight:700;font-size:16px;">Stock Agent</span>
              <a href="/langfuse" target="_blank"
                 style="color:#6366f1;text-decoration:none;font-size:14px;padding:2px 10px;
                        border:1px solid #6366f1;border-radius:6px;">
                Observability ↗
              </a>
              <a href="/screenshots" target="_blank"
                 style="color:#6366f1;text-decoration:none;font-size:14px;padding:2px 10px;
                        border:1px solid #6366f1;border-radius:6px;">
                Screenshots ↗
              </a>
            </div>
            """
        )

        gr.Markdown(
            "AI-powered stock analysis using **Amazon Bedrock + LangGraph ReAct**. "
            "Ask about real-time prices, historical data, or Amazon financial reports."
        )

        trace_url_state = gr.State("")

        with gr.Row():
            with gr.Column(scale=4):
                chatbot = gr.Chatbot(height=480, label="Stock Agent")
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

    return demo

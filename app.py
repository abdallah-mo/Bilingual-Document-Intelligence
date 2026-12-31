"""DocIntel DI-001: local inspection of trusted synthetic documents only."""
import base64
import io
import os
import tempfile
from pathlib import Path

from limits import Watch
from offline import restrict_network


def build(cache):
    os.environ["GRADIO_TEMP_DIR"] = str(cache)
    import gradio as gr
    from document import DocumentError, ingest, preview

    def load(data):
        if data is None:
            return None, gr.Radio(choices=[], value=None), "", "No document loaded"
        try:
            doc = ingest(data)
        except DocumentError as exc:
            return None, gr.Radio(choices=[], value=None), "", f"Rejected: {exc}"
        # Isolate the source from the LTR page prefix without modifying the evidence.
        choices = [(f"p. {b.page}  ·  \u2068{b.text}\u2069", b.key) for b in doc.blocks]
        return doc, gr.Radio(choices=choices, value=None), "", (
            f"{doc.pages} pages · {len(doc.blocks)} lines · Select a line to inspect."
        )

    def show(doc, key):
        if not doc or not key:
            return ""
        block = next((item for item in doc.blocks if item.key == key), None)
        if not block:
            return ""
        png = io.BytesIO()
        preview(doc, block).save(png, format="PNG")
        encoded = base64.b64encode(png.getvalue()).decode("ascii")
        return (f'<figure><figcaption>Page {block.page} of {doc.pages}</figcaption>'
                f'<img alt="Highlighted page {block.page}" style="width:100%" '
                f'src="data:image/png;base64,{encoded}"></figure>')

    with gr.Blocks(analytics_enabled=False, title="DocIntel | Evidence viewer",
                   delete_cache=(60, 300)) as ui:
        active = gr.State(None)
        gr.Markdown("# DocIntel · Evidence viewer\n"
                    "Local trial  /  Synthetic digital PDFs only  /  5 pages · 5 MiB")
        with gr.Row():
            with gr.Column():
                upload = gr.File(label="Upload PDF", file_types=[".pdf"], type="binary")
                status = gr.Textbox(value="No document loaded", label="Document", interactive=False)
                lines = gr.Radio(choices=[], label="Extracted lines", interactive=True,
                                 elem_id="evidence")
            with gr.Column():
                image = gr.HTML(elem_id="preview")
        upload.change(load, upload, [active, lines, image, status], api_visibility="private")
        lines.input(show, [active, lines], image, api_visibility="private")
    return ui


def launch(ui, port):
    ui.queue(default_concurrency_limit=1).launch(
        server_name="127.0.0.1", server_port=port, share=False, inbrowser=False,
        max_file_size=5 * 1024**2, prevent_thread_lock=True, quiet=True,
        footer_links=[], ssr_mode=False, run_history=False,
        css="#evidence label {width:100%;unicode-bidi:isolate} "
            "#evidence label span {unicode-bidi:plaintext;white-space:pre-wrap;font-size:16px} "
            "#preview figcaption {font-weight:600;padding:10px}",
    )


if __name__ == "__main__":
    attempts = []
    restrict_network(attempts)
    with Watch("evidence/demo-memory.csv"), tempfile.TemporaryDirectory(dir=".") as temp:
        ui = build(Path(temp).resolve())
        try:
            launch(ui, 7860)
            print("Open http://127.0.0.1:7860 • Ctrl+C to close", flush=True)
            ui.block_thread()
        finally:
            ui.close()
            if attempts:
                print("Blocked network attempts:", attempts)

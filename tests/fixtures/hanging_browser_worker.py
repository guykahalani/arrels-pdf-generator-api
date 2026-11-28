"""Real-browser timeout probe, kept outside the application worker's public contract."""

from app.rendering import pdf_worker

original = pdf_worker.render_guide_html


def hang_print_preparation(*args, **kwargs):
    source = original(*args, **kwargs)
    return source.replace(
        "</body>", "<script>window.arrelsPrintReady = new Promise(() => {});</script></body>"
    )


pdf_worker.render_guide_html = hang_print_preparation
pdf_worker.main()

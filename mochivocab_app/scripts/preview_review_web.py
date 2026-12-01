"""Start the local Stage 2 browser preview with sample words."""

import argparse
from html import escape
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from string import Template
from urllib.parse import parse_qs, urlsplit

from app.review_engine import build_typing_hint, evaluate_typing_answer, normalize_answer


SAMPLES = {
    "word": ("efficient", "có hiệu lực, có hiệu quả"),
    "phrase": ("make up", "bịa ra"),
}
PAGE = Template(Path(__file__).with_suffix(".html").read_text(encoding="utf-8"))


class ReviewPreviewHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.show_exercise()

    def do_POST(self) -> None:
        length = self.headers.get("Content-Length", "")
        if not length.isascii() or not length.isdecimal() or len(length) > 4 or int(length) > 4096:
            self.send_error(HTTPStatus.BAD_REQUEST)
            return
        fields = parse_qs(self.rfile.read(int(length)).decode("utf-8", errors="replace"))
        self.show_exercise(fields.get("answer", [""])[0])

    def show_exercise(self, answer: str | None = None) -> None:
        url = urlsplit(self.path)
        if url.path != "/":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        sample = parse_qs(url.query).get("sample", ["word"])[0]
        if sample not in SAMPLES:
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        word, meaning = SAMPLES[sample]
        state, message, correction = "", "", ""
        if answer is not None:
            if not normalize_answer(answer):
                state, message = "empty", "Hãy nhập từ hoặc cụm từ tiếng Anh."
            elif evaluate_typing_answer(word, answer):
                state, message = "correct", "Chính xác!"
            else:
                state, message = "wrong", "Chưa đúng"
                correction = f"Đáp án đúng: {word}"

        page = PAGE.substitute(
            meaning=escape(meaning),
            hint=escape(build_typing_hint(word)),
            answer=escape(answer or ""),
            sample=sample,
            word_current='aria-current="page"' if sample == "word" else "",
            phrase_current='aria-current="page"' if sample == "phrase" else "",
            state=state,
            invalid="true" if state in ("empty", "wrong") else "false",
            message=escape(message),
            correction=escape(correction),
        ).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(page)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), ReviewPreviewHandler) as server:
        print(f"Local preview: http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

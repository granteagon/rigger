"""Build an offline game file. The regular index.html works directly as well."""
import base64
import re
from pathlib import Path
import sys

source = Path(__file__).resolve().parent
def build():
    html = (source / "index.html").read_text(encoding="utf-8")
    css = (source / "game.css").read_text(encoding="utf-8")
    for font in ["display.woff2", "labels.woff2"]:
        encoded = base64.b64encode((source / font).read_bytes()).decode("ascii")
        css = css.replace("url(" + font + ")", "url(data:font/woff2;base64," + encoded + ")")
    licenses = (source / "FONTS.txt").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="game.css">', "<style>\n" + css + "\n</style>\n<!--\n" + licenses + "\n-->")
    for clip in re.findall(r'src="((?:voices/)?[a-z-]+)\.mp3"', html):
        encoded = base64.b64encode((source / f"{clip}.mp3").read_bytes()).decode("ascii")
        html = html.replace(f'src="{clip}.mp3"', f'src="data:audio/mpeg;base64,{encoded}"')
    for script in ["audio.js", "portraits.js", "scenarios.js", "game.js"]:
        code = (source / script).read_text(encoding="utf-8")
        html = html.replace(f'<script src="{script}"></script>', "<script>\n" + code + "\n</script>")
    return html

if __name__ == "__main__":
    Path(sys.argv[1]).write_text(build(), encoding="utf-8")

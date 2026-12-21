"""Builds index.html (local images) and board-standalone.html (images embedded)."""
import base64, pathlib, re
here = pathlib.Path(__file__).parent
src = (here / "board.src.html").read_text()
(here / "index.html").write_text(re.sub(r'src="([\w-]+\.webp)"', r'src="optimized/\1"', src))
embed = lambda m: 'src="data:image/webp;base64,%s"' % base64.b64encode((here / "optimized" / m[1]).read_bytes()).decode()
(here / "board-standalone.html").write_text(re.sub(r'src="([\w-]+\.webp)"', embed, src))

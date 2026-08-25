import os
import sys
import struct
from pathlib import Path

from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtWidgets import QApplication

def generate_ico_for_app(svg_path: Path, out_path: Path):
    print(f"Generating {out_path.name} from {svg_path.name}...")
    
    if not svg_path.exists():
        print(f"Error: {svg_path} not found.")
        sys.exit(1)
        
    renderer = QSvgRenderer(str(svg_path))
    sizes = [16, 32, 48, 64, 128, 256]
    
    images_data = []
    for size in sizes:
        img = QImage(size, size, QImage.Format_ARGB32)
        img.fill(0)
        painter = QPainter(img)
        renderer.render(painter)
        painter.end()
        
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        img.save(buf, "PNG")
        images_data.append((size, buf.data().data()))

    with open(out_path, "wb") as f:
        f.write(struct.pack("<HHH", 0, 1, len(sizes)))
        offset = 6 + 16 * len(sizes)
        for size, data in images_data:
            w = size if size < 256 else 0
            h = size if size < 256 else 0
            f.write(struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(data), offset))
            offset += len(data)
        for size, data in images_data:
            f.write(data)
            
    print(f"Generated {out_path} with sizes {sizes}")

def generate_icons():
    app = QApplication(sys.argv)
    
    current_dir = Path(__file__).parent.resolve()
    project_root = current_dir.parent
    
    poise_svg = project_root / "poise" / "assets" / "icon_desk.svg"
    poise_out = current_dir / "poise.ico"
    generate_ico_for_app(poise_svg, poise_out)
    
    align_svg = project_root / "align" / "assets" / "icon_app.svg"
    align_out = current_dir / "align.ico"
    generate_ico_for_app(align_svg, align_out)

if __name__ == "__main__":
    generate_icons()

import argparse
from pathlib import Path
from pptx import Presentation
from pptx.util import Pt


def parse_markdown(md: str):
    slides = []
    current = None
    for line in md.splitlines():
        line = line.rstrip()
        if line.startswith("## "):
            if current:
                slides.append(current)
            current = {"title": line[3:].strip(), "bullets": []}
        elif line.startswith("- ") and current:
            current["bullets"].append(line[2:].strip())
    if current:
        slides.append(current)
    return slides


def build(slides, output_path):
    prs = Presentation()
    prs.slide_width = 12192000  # 13.333 in (16:9)
    prs.slide_height = 6858000  # 7.5 in

    for s in slides:
        layout = prs.slide_layouts[1]  # title + content
        slide = prs.slides.add_slide(layout)
        slide.shapes.title.text = s["title"]

        body = slide.placeholders[1]
        tf = body.text_frame
        tf.clear()
        for i, b in enumerate(s["bullets"]):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = b
            p.level = 0
            p.font.size = Pt(20)

    prs.save(output_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    md = input_path.read_text(encoding="utf-8")
    slides = parse_markdown(md)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    build(slides, str(output_path))
    print(f"Generated {output_path} with {len(slides)} slides")


if __name__ == "__main__":
    main()

from pathlib import Path

from PIL import Image, ImageDraw


frames_dir = Path("/tmp/design-mockup-debug/frames")
indices = [0, 52, 105, 157, 210, 240, 329]
thumb_size = (216, 384)
label_height = 34
sheet = Image.new("RGB", (thumb_size[0] * len(indices), thumb_size[1] + label_height), "#111111")
draw = ImageDraw.Draw(sheet)
for index, frame_index in enumerate(indices):
    path = frames_dir / f"frame-{frame_index:04d}.png"
    image = Image.open(path).convert("RGB")
    image.thumbnail(thumb_size, Image.Resampling.LANCZOS)
    left = index * thumb_size[0] + (thumb_size[0] - image.width) // 2
    top = label_height + (thumb_size[1] - image.height) // 2
    sheet.paste(image, (left, top))
    draw.text((index * thumb_size[0] + 8, 9), f"frame {frame_index}", fill="white")
sheet.save("/tmp/design-mockup-debug/contact-sheet.png")

from PIL import Image, ImageDraw, ImageFont
import time
from util import wrap
from waveshare_epd import epd2in9_V2


class MyEpd:
    def __init__(self) -> None:
        """
        # Landscape 2.9inch, 296x128 E-Paper display

        Only black & white currently implemented; no 4-grey.

        ## Drawing
        After drawing, run `.full_update()` to see the changes.
        For partial updates, use `.base_update` to update the baseline image
        and then use `.partial_update` to update it partially.

        ### Drawing text
        Use `.draw_text` or `.draw_truncated_text`.
        Full wrapping has not been implemented yet.

        ### Drawing images
        Use `.draw_image`. The image must be a monochrome `bmp`.

        ### Draw geometry
        Use any of the following.
        - `.draw.line((x1, y1, x2, y2), fill=0)`
        - `.draw.rectangle((x, y, x2, y2), fill=0)`
        - `.draw.arc((?, ?, ?, ?), 0, 360, fill=0)`
        - `.draw.chord((?, ?, ?, ?), 0, 360, fill=0)`

        ## Pinout

        ```
        |  EPD - pi          |
        |--------------------|
        |  VCC - 3.3V (1)    |
        |  GND - GND (6)     |
        |  DIN - MOSI (19)   |
        |  CLK - CLK (23)    |
        |   CS - CS0 (24)    |
        |   DC - GPIO25 (22) |
        |  RST - GPIO17 (11) |
        | BUSY - GPIO24 (18) |
        ```
        """
        # TODO: permit other pinouts
        self.updating = False
        self.epd = epd2in9_V2.EPD()
        self.reset()

    def reset(self):
        self.epd.init_Fast()
        self.clear_canvas()

    def clear_canvas(self):
        self.canvas = Image.new("1", (self.epd.height, self.epd.width), 255)
        self.draw = ImageDraw.Draw(self.canvas)

    def clear(self, keep_canvas=False):
        """Clear the EPD. (Seems to struggle after partial updates)."""
        self.epd.Clear()
        if not keep_canvas:
            self.clear_canvas()

    def draw_line(self, x1: int, y1: int, x2: int, y2: int, fill=0):
        self.draw.line((x1, y1, x2, y2), fill=fill)

    def draw_rect(self, x1: int, y1: int, x2: int, y2: int, fill=0):
        self.draw.rectangle((x1, y1, x2, y2), fill=fill)

    def draw_text(self, x: int, y: int, text: str, c=0, size=24, font="SyneMono.ttf"):
        self.draw.text((x, y), text, fill=c, font=ImageFont.truetype(f"./fonts/{font}", size))

    def draw_truncated_text(self, x: int, y: int, w: int, text: str, c=0, size=24, font="SyneMono.ttf") -> list[str]:
        """Draw text up to maximum width `w`, truncating with "..." if necessary, and return the truncated lines"""
        l: int = self.draw.textlength(text, font=ImageFont.truetype(f"./fonts/{font}", size))
        if l < w:  # if length within width, just draw it normally
            self.draw_text(x, y, text, c=c, size=size, font=font)
            return []
        else:
            lines = wrap(int((w / l) * len(text)), text)
            self.draw_truncated_text(x, y, w, f"{lines[0]}...", c=c, size=size, font=font)
            return lines[1:]

    def draw_wrapped_text(self, x: int, y: int, w: int, text: str, c=0, size=24, font="SyneMono.ttf"):
        l: int = self.draw.textlength(text, font=ImageFont.truetype(f"./fonts/{font}", size))
        self.draw_text(x, y, "\n".join(wrap(int((w / l) * len(text)), text)), c=c, size=size, font=font)

    def draw_image(self, x: int, y: int, path: str):
        """Image must be monochrome `bmp`"""
        # TODO: resizing
        self.canvas.paste(Image.open(path), (x, y))

    def full_update(self):
        while self.updating:
            time.sleep(0.1)
        self.updating = True
        self.epd.display(self.epd.getbuffer(self.canvas))
        self.updating = False

    def base_update(self):
        while self.updating:
            time.sleep(0.1)
        self.updating = True
        self.epd.display_Base(self.epd.getbuffer(self.canvas))
        self.updating = False

    def partial_update(self, x1=0, y1=0, x2: int | None = None, y2: int | None = None):
        """
        Partially update the portion of the screen between `(x1, y1)` and `(x2, y2)`.
        It only works after running `.base_update()` on the baseline image.
        It will work with its default coordinates, just with a tiny bit more flashing.
        Afterwards, you need to run `.reset()`.
        """
        while self.updating:
            time.sleep(0.1)
        self.updating = True
        h, w = self.epd.width, self.epd.height  # landscape
        part = self.canvas.crop([x1, y1, x2 or w, y2 or h])
        self.canvas.paste(part, (x1, y1))
        self.epd.display_Partial(self.epd.getbuffer(self.canvas))
        self.updating = False

    def fullscreen_image(self, path: str):
        self.epd.display(self.epd.getbuffer(Image.open(path)))

    def sleep(self):
        self.epd.sleep()


# TODO: try vertical stuff
# TODO: try 4-grey stuff

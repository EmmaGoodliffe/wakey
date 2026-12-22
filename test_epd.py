import time
from epd import MyEpd

epd = MyEpd()

epd.draw_image(0, 0, "./icons/bed 24x24 mono.bmp")
epd.draw_text(0, 32, "EPD is working :)", size=32)
epd.base_update()
for i in range(3):
    x = i * (24 + 4)
    y = 80
    epd.draw_rect(x, y, x + 24, y + 24)
    epd.partial_update()
    time.sleep(1)
epd.reset()
epd.clear()
epd.sleep()

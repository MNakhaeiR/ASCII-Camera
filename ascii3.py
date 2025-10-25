# -------------------------------------------------
#  ASCII CAMERA – PORTRAIT ONLY – KIVY
# -------------------------------------------------
from kivy.app import App
from kivy.uix.image import Image
from kivy.clock import Clock
from kivy.graphics.texture import Texture
from kivy.core.window import Window
from kivy.config import Config
import cv2
import numpy as np
from PIL import Image as PILImage, ImageEnhance

# ---------- 1. FORCE PORTRAIT ----------
Config.set('graphics', 'rotation', '0')      # 0 = portrait
Config.set('graphics', 'resizable', '0')    # no user-resize
Config.write()

# ---------- 2. CONFIG ----------
chars        = np.asarray(list(" .:-=+*#%@"))
scale        = 0.07          # smaller = more detail
scale_x      = 2.0          # stretch chars horizontally
BRIGHT_GRAY  = 60
BRIGHT_COLOR = 40
TARGET_RATIO = 9 / 16        # 9:16 = portrait video

# ---------- 3. WEBCAM ----------
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  720)   # portrait-friendly resolution
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1280)

# ---------- 4. KIVY APP ----------
class AsciiCam(App):
    def build(self):
        self.img = Image()
        Clock.schedule_interval(self.update, 1.0 / 30.0)
        return self.img

    # -------------------------------------------------
    #  9:16 FITTER – always centred
    # -------------------------------------------------
    def fit_9_16(self, win_w, win_h):
        target_h = win_h
        target_w = int(win_h * TARGET_RATIO)          # try to fill height
        if target_w > win_w:                          # too wide → fill width
            target_w = win_w
            target_h = int(win_w / TARGET_RATIO)
        offset_x = (win_w - target_w) // 2
        offset_y = (win_h - target_h) // 2
        return target_w, target_h, offset_x, offset_y

    # -------------------------------------------------
    #  ASCII conversion (unchanged)
    # -------------------------------------------------
    def frame_to_ascii(self, frame):
        gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        color = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        gray  = cv2.convertScaleAbs(gray,  alpha=1.0, beta=BRIGHT_GRAY)
        color = cv2.convertScaleAbs(color, alpha=1.0, beta=BRIGHT_COLOR)

        img = PILImage.fromarray(gray)
        img = ImageEnhance.Contrast(img).enhance(1.7)

        S = (int(img.size[0] * scale * scale_x), int(img.size[1] * scale))
        img_small   = np.array(img.resize(S))
        color_small = np.array(PILImage.fromarray(color).resize(S))

        img_small = (img_small / 255.0) * (len(chars) - 1)
        ascii_img = chars[img_small.astype(int)]

        h, w = ascii_img.shape
        out = np.zeros((h * 10, w * 6, 3), dtype=np.uint8)
        for y in range(h):
            for x in range(w):
                cv2.putText(out, ascii_img[y, x], (x * 6, y * 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.35,
                            tuple(int(v) for v in color_small[y, x]), 1, cv2.LINE_AA)
        return out

    # -------------------------------------------------
    #  UPDATE – always 9:16, portrait
    # -------------------------------------------------
    def update(self, dt):
        ret, frame = cap.read()
        if not ret:
            return

        ascii_frame = self.frame_to_ascii(frame)

        win_w, win_h = Window.size
        disp_w, disp_h, ox, oy = self.fit_9_16(win_w, win_h)

        resized = cv2.resize(ascii_frame,
                             (disp_w, disp_h),
                             interpolation=cv2.INTER_NEAREST)

        canvas = np.zeros((win_h, win_w, 3), dtype=np.uint8)
        canvas[oy:oy+disp_h, ox:ox+disp_w] = resized

        buf = cv2.flip(canvas, 0).tobytes()
        texture = Texture.create(size=(win_w, win_h), colorfmt='rgb')
        texture.blit_buffer(buf, colorfmt='rgb', bufferfmt='ubyte')
        self.img.texture = texture

# ---------- 5. RUN ----------
if __name__ == '__main__':
    Window.fullscreen = 'auto'          # true full-screen
    AsciiCam().run()

import atexit
atexit.register(lambda: cap.release())
from PIL import ImageFont
import time, math
from ui.mascot import draw_mascot, draw_night_mini

class ModernTheme:
    def __init__(self): self.font = ImageFont.load_default()

    def _header(self, draw, title):
        draw.rectangle((0,0,83,10), fill="white")
        draw.text((2,1), title, font=self.font, fill="black")

    def _vol_bars(self, draw, vol, x, y):
        for i, h in enumerate((3,5,8)):
            bx = x+i*5
            if vol >= (i+1)*33: draw.rectangle((bx,y+(8-h),bx+3,y+8), fill="white")
            else:               draw.rectangle((bx,y+(8-h),bx+3,y+8), outline="white")

    def draw_boot(self, draw, frame):
        lx = max(4, 84-frame*6)
        draw.text((lx,4), "JARVIS", font=self.font, fill="white")
        draw.line((lx,12,lx+35,12), fill="white")
        if frame >= 12: draw.text((4,16),"HOME ASSISTANT"[:frame-11],font=self.font,fill="white")
        if frame >= 20:
            draw.rectangle((4,30,79,36), outline="white")
            draw.rectangle((4,30,4+int(min(frame-20,40)*74/40),36), fill="white")
        if frame >= 38: draw.text((28,39), "READY!", font=self.font, fill="white")
        draw.text((4,39), "."*((frame//4)%4), font=self.font, fill="white")

    def draw_home(self, draw, snap, frame):
        draw.line((46,0,46,47), fill="white")
        draw.text((2,2),  time.strftime("%H:%M"), font=self.font, fill="white")
        draw.text((2,12), time.strftime("%a %d"), font=self.font, fill="white")
        draw.text((2,22), snap.get("weather_temp","--C"),     font=self.font, fill="white")
        draw.text((2,32), snap.get("weather_desc","")[:6],    font=self.font, fill="white")
        icons = "".join([
            "L" if snap.get("relay_light")  else "",
            "F" if snap.get("relay_fan")    else "",
            "T" if snap.get("timer_active") else "",
            "A" if snap.get("alarm_set")    else "",
            ">" if snap.get("is_playing")   else "",
        ])
        draw.text((2,41), icons, font=self.font, fill="white")
        draw_mascot(draw, frame, int(time.strftime("%H")))

    def draw_listening(self, draw, frame):
        self._header(draw, "LISTENING ...")
        for i in range(6):
            h = int(abs(math.sin(frame*0.45+i*0.9))*14)+3
            draw.line((5+i*13,36-h,5+i*13,36), fill="white", width=4)
        draw.text((30,40), "speak now", font=self.font, fill="white")

    def draw_weather(self, draw, snap, frame):
        self._header(draw, "WEATHER")
        draw.text((2,13),  "OUT:", font=self.font, fill="white")
        draw.text((22,13), snap.get("weather_temp",""),      font=self.font, fill="white")
        draw.text((2,23),  snap.get("weather_desc","")[:10], font=self.font, fill="white")
        draw.text((2,33),  f"Feel {snap.get('weather_feels','')}", font=self.font, fill="white")

    def draw_sensor(self, draw, snap, frame):
        self._header(draw, "ROOM SENSOR")
        lt = snap.get("local_temp"); lh = snap.get("local_humidity")
        if lt is None:
            draw.text((10,22), "No sensor data", font=self.font, fill="white"); return
        draw.text((2,14), str(lt), font=self.font, fill="white")
        draw.text((26,14), "C", font=self.font, fill="white")
        draw.rectangle((2,28,80,34), outline="white")
        draw.rectangle((2,28,2+int(lh*78/100),34), fill="white")
        draw.text((2,37), f"Humidity {lh}%", font=self.font, fill="white")
        draw.text((2,44), snap.get("local_comfort",""), font=self.font, fill="white")

    def draw_music(self, draw, snap, frame):
        self._header(draw, "MUSIC")
        song = snap.get("current_song") or "No track"
        offset = (frame//2) % max(1, len(song))
        draw.text((2,13), (song*2+"   ")[offset:offset+13], font=self.font, fill="white")
        if snap.get("is_playing"):
            draw.rectangle((5,25,78,29), outline="white")
            draw.rectangle((5,25,5+(frame*2)%72,29), fill="white")
        vol = snap.get("volume",60)
        self._vol_bars(draw, vol, 5, 35)
        draw.text((25,35), f"VOL {vol}%", font=self.font, fill="white")
        if snap.get("is_playing"): draw.text((65,35), ">>", font=self.font, fill="white")

    def draw_devices(self, draw, snap, frame):
        self._header(draw, "DEVICES")
        for i,(key,label) in enumerate([("relay_light","LIGHT"),("relay_fan","FAN"),
                                         ("relay_relay3","R-3"),("relay_relay4","R-4")]):
            x=2+(i%2)*42; y=14+(i//2)*17; on=snap.get(key,False)
            draw.rectangle((x,y,x+38,y+13), fill="white" if on else None, outline="white")
            draw.text((x+2,y+3), f"{label}:{"ON" if on else "OFF"}",
                      font=self.font, fill="black" if on else "white")

    def draw_timer(self, draw, snap, frame):
        self._header(draw, "TIMER")
        rem=snap.get("timer_remaining",0); m,s=divmod(rem,60)
        draw.text((16,16), f"{m:02d}:{s:02d}", font=self.font, fill="white")
        draw.text((2,32), snap.get("timer_label",""), font=self.font, fill="white")
        if rem > 0:
            draw.arc((56,12,80,36), 270, 270+int(360*rem/max(rem+rem%60,1)), fill="white")

    def draw_stats(self, draw, snap, frame):
        self._header(draw, "STATS")
        draw.text((2,12), f"IP:{snap.get('cached_ip','...')}",  font=self.font, fill="white")
        draw.text((2,22), time.strftime("%H:%M:%S"),          font=self.font, fill="white")
        if snap.get("alarm_set"):    draw.text((2,32),"ALARM SET",  font=self.font,fill="white")
        if snap.get("fan_auto_mins",0):
            draw.text((2,42),f"FAN AUTO {snap['fan_auto_mins']}m",font=self.font,fill="white")

    def draw_timer_alert(self, draw, frame):
        if (frame//4)%2==0:
            draw.rectangle((0,0,83,47), fill="white")
            draw.text((8,14),  "TIME IS UP!",    font=self.font, fill="black")
            draw.text((14,26), "tap to dismiss", font=self.font, fill="black")

    def draw_alarm_alert(self, draw, frame):
        if (frame//4)%2==0:
            draw.rectangle((0,0,83,47), fill="white")
            draw.text((22,14), "ALARM!",          font=self.font, fill="black")
            draw.text((14,26), "tap to dismiss",  font=self.font, fill="black")

    def draw_screensaver(self, draw, frame):
        x=abs((frame%120)-60)//3; y=abs((frame%80)-40)//4+2
        draw.text((x,y),   time.strftime("%H:%M"), font=self.font, fill="white")
        draw.text((x,y+12),time.strftime("%d/%m"), font=self.font, fill="white")
        draw_night_mini(draw, frame)

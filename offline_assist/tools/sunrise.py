import math, datetime, time as _time

def _sun_time(lat, lon, n, rising):
    B     = math.radians(360/365*(n-81))
    EoT   = 9.87*math.sin(2*B) - 7.53*math.cos(B) - 1.5*math.sin(B)
    tc    = 4*lon + EoT
    lat_r = math.radians(lat)
    decl  = math.radians(23.45*math.sin(math.radians(360/365*(n-81))))
    ha    = math.degrees(math.acos(-math.tan(lat_r)*math.tan(decl)))
    utc_h = (12 - ha/15 - tc/60) if rising else (12 + ha/15 - tc/60)
    local_h = (utc_h + _time.timezone/-3600) % 24
    h = int(local_h); m = int((local_h-h)*60)
    return datetime.time(h, m)

def get_sunrise_sunset(lat, lon):
    n = datetime.date.today().timetuple().tm_yday
    return _sun_time(lat, lon, n, True), _sun_time(lat, lon, n, False)

import re
from logger import get_logger

log = get_logger(__name__)

class CommandParser:
    _LIGHT  = {"light","lights","lamp","bulb"}
    _FAN    = {"fan","fans","cooler"}
    _R3     = {"relay three","relay 3","socket three","socket 3"}
    _R4     = {"relay four","relay 4","socket four","socket 4"}
    _ON     = {"on","start","enable","activate","switch on","turn on"}
    _OFF    = {"off","stop","disable","deactivate","switch off","turn off"}
    _SCENES = {"morning","night","work","relax"}
    _MUSIC  = {"music","song","track","play"}
    _RADIO  = {"radio","stream","live"}

    def parse(self, text: str) -> dict:
        t = text.lower().strip()
        result = self._parse(t)
        log.debug("[CMD] Parse  %-40s → %s", f'"{t}"', result)
        return result

    def _parse(self, t: str) -> dict:
        if "fan" in t and "for" in t:
            nums = re.findall(r"\d+", t)
            if nums: return {"action":"fan_auto","minutes":int(nums[0])}
        for dev, bank in [("light",self._LIGHT),("fan",self._FAN),
                           ("relay3",self._R3),  ("relay4",self._R4)]:
            if any(w in t for w in bank):
                if any(w in t for w in self._ON):  return {"action":"relay_on",  "device":dev}
                if any(w in t for w in self._OFF): return {"action":"relay_off", "device":dev}
        for scene in self._SCENES:
            if scene in t: return {"action":"scene","name":scene}
        if "timer" in t:
            if any(w in t for w in ("clear","cancel","stop","delete")):
                return {"action":"timer_clear"}
            nums = re.findall(r"\d+", t)
            if nums: return {"action":"timer_set","minutes":int(nums[0])}
        if "alarm" in t:
            if any(w in t for w in ("clear","cancel","stop","delete")):
                return {"action":"alarm_clear"}
            nums = re.findall(r"\d+", t)
            if len(nums)>=2: return {"action":"alarm_set","hour":int(nums[0]),"minute":int(nums[1])}
            if len(nums)==1: return {"action":"alarm_set","hour":int(nums[0]),"minute":0}
        if any(w in t for w in self._RADIO): return {"action":"radio"}
        if any(w in t for w in self._MUSIC):
            if "stop"  in t: return {"action":"music_stop"}
            if "pause" in t: return {"action":"music_pause"}
            if "next"  in t: return {"action":"music_next"}
            if "prev"  in t or "back" in t: return {"action":"music_prev"}
            return {"action":"music_play"}
        if "volume" in t:
            if "up"   in t or "louder"  in t: return {"action":"volume_up"}
            if "down" in t or "quieter" in t: return {"action":"volume_down"}
            if "max"  in t or "maximum" in t: return {"action":"volume_max"}
            if "mute" in t:                   return {"action":"volume_mute"}
        if "temperature" in t or "sensor" in t: return {"action":"show_sensor"}
        if "weather"     in t:                  return {"action":"show_weather"}
        if "time"        in t:                  return {"action":"tell_time"}
        if "date"        in t:                  return {"action":"tell_date"}
        if "status"      in t or "ip" in t:     return {"action":"show_stats"}
        return {"action":"unknown","text":t}

import datetime

def get_greeting() -> str:
    h = datetime.datetime.now().hour
    if   5  <= h < 12: return "Good morning! I am ready."
    elif 12 <= h < 17: return "Good afternoon! I am ready."
    elif 17 <= h < 21: return "Good evening! I am ready."
    else:              return "Night mode active. Ready when you are."

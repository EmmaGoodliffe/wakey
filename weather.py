from datetime import datetime
from json import loads as load_json
from requests import get
from util import first, only

with open(".env.json", encoding="utf-8") as f:
    env_json = load_json(f.read())


def get_rain_time(area: str):
    """
    get time of next rain today (or `None` if no significant chance of rain).

    UK towns work for `area`.
    """
    url = (
        f"https://api.worldweatheronline.com/premium/v1/weather.ashx?key={env_json['WWO_API_KEY']}&q={area}&format=json"
    )
    result = get(url).json()
    weather = first(result["data"]["weather"])
    if weather == None:
        raise Exception("no weather")
    print("⛅ got weather for", only(result["data"]["request"])["query"])
    forecasts = weather["hourly"]
    time_codes = [fc["time"].rjust(4, "0") for fc in forecasts]
    times = [datetime.now().replace(hour=int(t[:2]), minute=int(t[2 + 1 :]), second=0) for t in time_codes]
    rain_chances = [int(fc["chanceofrain"]) for fc in forecasts]
    try:
        max_rain_time, max_rain_chance = only(
            [(t, r) for t, r in zip(times, rain_chances) if datetime.now() < t and r == max(rain_chances)]
        )
        print(f"🌧️ greatest chance of rain ({max_rain_chance}) at {max_rain_time}")
        first_rain_time = first([t for t, r in zip(times, rain_chances) if datetime.now() < t and r > 50])
        return None if first_rain_time == None else first_rain_time.strftime("%H:%M")
    except:
        print("🌧️ error forecasting rain")
        return None

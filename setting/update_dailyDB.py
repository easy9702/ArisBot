import os
import asyncio
from datetime import datetime, timedelta, timezone
from utils.util import get_current_location, get_now, async_get
from utils.logger import mcp_server_logger

from dotenv import load_dotenv
load_dotenv()

ABS_ZERO = -273.15

DEFAULT_LATITUDE = "37.3873"
DEFAULE_LONGITUDE = "126.9571"

db_call_logger = mcp_server_logger(
    logger_name = "UpdateDBLogger"
)

async def openweather_get_weather(lat = 999, lon = 999):


    def climate_to_table(data_json, city_info):

        summary = []
        date = []
        clock = []
        temperature = []
        feels_temperature = []
        humidity = []
        cloud = []
        wind = []
        rain_prob = []
        rain = []

        if city_info["name"] == "Gunpo":
            city_info["name"] = "Anyang-si"
        # https://openweathermap.org/weather-data?utm_source=chatgpt.com
        for idx, climate_state in enumerate(data_json):
            if idx == 16: break
            utc_time = datetime.fromtimestamp(climate_state["dt"], tz=timezone.utc)
            kst = timezone(timedelta(hours=9))
            kst_time = utc_time.astimezone(kst)
            dt_txt = kst_time.strftime("%Y-%m-%d %H:%M:%S")

            year, month, day, hour, minute, second, weekday = get_now()

            dt_obj = datetime.strptime(dt_txt, "%Y-%m-%d %H:%M:%S")

            summary.append(f"{climate_state["weather"][0]["main"]} : {climate_state["weather"][0]["description"]}")
            date.append(f"{dt_obj.year}/{dt_obj.month}/{dt_obj.day}")
            clock.append(f"{dt_obj.hour:02}:{dt_obj.minute:02}")
            temperature.append(round(climate_state["main"]["temp"] + ABS_ZERO, 1))
            feels_temperature.append(round(climate_state["main"]["feels_like"] + ABS_ZERO, 1))
            humidity.append(climate_state["main"]["humidity"])
            rain_prob.append(climate_state["pop"])
            cloud.append(climate_state["clouds"]["all"])
            wind.append(climate_state["wind"]["speed"])
            rain_amount = climate_state.get("rain", None) or climate_state.get("snow", None)
            rain.append(rain_amount.get("1h", 0) if rain_amount else 0)

        value = f"""<날씨 정보>

    도시 : {city_info["name"]}
        
        \n"""

        for idx, value_ in enumerate(date):
            if idx == 0:
                value += "\n|날짜|"
            value += f"{value_} |"

        for idx, value_ in enumerate(clock):
            if idx == 0:
                value += "\n|시각|"
            value += f"{value_} |"

        for idx, value_ in enumerate(temperature):
            if idx == 0:
                value += "\n|기온|"
            value += f"{value_} |"

        for idx, value_ in enumerate(feels_temperature):
            if idx == 0:
                value += "\n|체감 온도|"
            value += f"{value_} |"
        
        for idx, value_ in enumerate(cloud):
            if idx == 0:
                value += "\n|구름 양(%)|"
            value += f"{value_} |"

        for idx, value_ in enumerate(humidity):
            if idx == 0:
                value += "\n|습도(%)|"
            value += f"{value_} |"

        for idx, value_ in enumerate(rain_prob):
            if idx == 0:
                value += "\n|강우확률(%)|"
            value += f"{value_} |"

        for idx, value_ in enumerate(rain):
            if idx == 0:
                value += "\n|시간 당 강수량(mm/h)|"
            value += f"{value_} |"

        for idx, value_ in enumerate(wind):
            if idx == 0:
                value += "\n|풍속(m/s)|"
            value += f"{value_} |"

        value += "\n</날씨 정보>"
        return value

  
    if lat == 999 or lon == 999:
        current_location = get_current_location()
        if current_location:
            lat = current_location["latitude"]
            lon = current_location["longitude"]
        else:
            lat = DEFAULT_LATITUDE
            lon = DEFAULE_LONGITUDE

    API_KEY = os.getenv("OPEN_WEATHER_MAP_API_KEY")
    
    # get entire weather
    #resp = requests.get(f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={API_KEY}")

    resp = await async_get(f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={API_KEY}")
    print(type(resp["cod"]))
    if str(resp["cod"]) == "200":
        data = resp["list"]
        city_info = resp["city"]
        output = climate_to_table(data, city_info)
        db_call_logger.info(f"Call `openweathermap api` succeeded for `{city_info}`")
    else:
        db_call_logger.error(f"Call `openweathermap api` failed with error {resp["cod"]}")
        city_info = "None"
        output = ""

    # get air_pollution

    #resp = requests.get(f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={API_KEY}")

    resp = await async_get(f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={API_KEY}")
    try:
        data = resp["list"][0]
        
        aqi_match = {
            1 : "매우 좋음",
            2 : "좋음",
            3 : "보통",
            4 : "나쁨",
            5 : "매우 나쁨",
        }

        db_call_logger.info(f"Call `openweathermap air pollution api` succeeded for `{city_info}`")

        output += f"""\n\n<대기질 정보>
- 대기질 총평 : {aqi_match[data["main"]["aqi"]]}
- 미세먼지 농도 : {data["components"]["pm10"]}
-- 미세먼지 농도 별 기준
--- 0~30 : 양호
--- 31~70 : 보통
--- 71~140 : 주의
--- 141~ : 실외 활동 자제
- 초미세먼지 농도 : {data["components"]["pm2_5"]}
-- 초미세먼지 농도 별 기준
--- 0~15 : 양호
--- 16~35 : 보통
--- 36~70 : 주의
--- 71~ : 실외 활동 자제

<대기질 정보>
"""
    except:
        db_call_logger.error(f"Call `openweathermap air pollution api` failed")
    
    return output, {"lat" : lat, "lon" : lon}# filename

async def daily_update():

    year, month, day, hour, minute, second, weekday = get_now()


    path = os.path.join("dailyDB",year, month, day)
    os.makedirs(path, exist_ok=True)

    today_weather, coordinate = await openweather_get_weather(
        latitude= DEFAULT_LATITUDE,
        longitude= DEFAULE_LONGITUDE
    )

    with open(os.path.join(path, f"weather_{coordinate["lat"]}_{coordinate["lon"]}.md"), "w") as f:
        # 날씨 업데이트
        f.write(today_weather)

    return 0


if __name__ == "__main__":
    asyncio.run(daily_update())
    #daily_update()
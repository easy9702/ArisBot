import requests
import aiohttp
from math import cos, radians, sqrt

from datetime import datetime

timeout = aiohttp.ClientTimeout(
    total=40
)

async def async_post(url, payload, headers = None):
    async with aiohttp.ClientSession(timeout = timeout) as session:
        async with session.post(url, json=payload, headers = headers) as resp:
            resp.raise_for_status()
            response = await resp.json()
            
    return response

async def async_get(url, headers = None):
    async with aiohttp.ClientSession(timeout = timeout) as session:
        async with session.get(url) as response:
            return await response.json()

def get_now(given_time = None):

    if given_time is None:
        now = datetime.now()
    else:
        now = given_time

    year = str(now.year)
    month = f"{now.month:02d}"
    day = f"{now.day:02d}"
    hour = f"{now.hour:02d}"
    minute = f"{now.minute:02d}"
    second = f"{now.second:02d}"
    weekday = now.strftime("%a")

    return year, month, day, hour, minute, second, weekday

def return_current_status(location = None, lang = "ko"):

    year, month, day, hour, minute, second, weekday = get_now()

    if location: 
        try: #for kakaotalk style
            region, city = location.split("/")
            current_location = {
                "region" : region,
                "city" : city
            }
        except:
            current_location = get_current_location()
    else:
        current_location = get_current_location()

    base_system_prompt = f"""

<기본 정보>

## 신상 정보

- 자택 위치(도시) : 안양

## 현재 시간

- {year}년 {month}월 {day}일 ({weekday})
- {hour}:{minute}:{second}

## 현재 위치

- 지역 : {current_location["region"]}
- 도시 : {current_location["city"]} 

</기본 정보>


"""
    
    return base_system_prompt


def get_current_location():
    try:
        response = requests.get("https://ipinfo.io/json")
        data = response.json()
        
        loc = data.get("loc", "")
        city = data.get("city", "")
        region = data.get("region", "")
        country = data.get("country", "")
        
        latitude, longitude = loc.split(",") if loc else ("", "")
        
        return {
            "latitude": latitude,
            "longitude": longitude,
            "city": city,
            "region": region,
            "country": country
        }
    
    except Exception as e:
        print("위치 정보를 가져오는 중 오류 발생:", e)
        return None


def distance_between_loc(coord1, coord2):
    lat1 = coord1["lat"]
    lon1 = coord1["lon"]
    lat2 = coord2["lat"]
    lon2 = coord2["lon"]
    KM_PER_DEG = 111  # 위도 1도 = 약 111km
    dlat = (lat2 - lat1) * KM_PER_DEG
    dlon = (lon2 - lon1) * KM_PER_DEG * cos(radians((lat1 + lat2) / 2))
    return sqrt(dlat**2 + dlon**2)


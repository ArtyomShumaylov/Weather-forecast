import customtkinter
import requests
import asyncio
import threading
from datetime import datetime

weather_code_translations = {
    0: "Ясно",
    1: "Преимущественно ясно",
    2: "Переменная облачность",
    3: "Пасмурно",
    45: "Туман",
    48: "Иней",
    51: "Слабая морось",
    53: "Морось",
    55: "Сильная морось",
    56: "Слабый ледяной дождь",
    57: "Ледяной дождь",
    61: "Слабый дождь",
    63: "Дождь",
    65: "Сильный дождь",
    66: "Слабый ледяной дождь",
    67: "Ледяной дождь",
    71: "Слабый снег",
    73: "Снег",
    75: "Сильный снег",
    77: "Снежные зерна",
    80: "Кратковременный дождь",
    81: "Дождь",
    82: "Сильный ливень",
    85: "Слабый снегопад",
    86: "Сильный снегопад",
    95: "Гроза",
    96: "Гроза с градом",
    99: "Сильная гроза с градом"
}

modes_day = ["сегодня", "день", "погода сегодня", "седня", "1", "прогноз сегодня"]
modes_oneTemp = ["температура", "темп", "температ", "температура дня", "2", "температура сегодня"]
modes_3DayForecast = ["три дня", "три", "прогноз на 3 дня", "прогноз", "прогноз за 3 дня", "3"]


def get_coordinates(city_name):
    """Get lat/lon using Open-Meteo Geocoding API [[11]]"""
    try:
        url = "https://geocoding-api.open-meteo.com/v1/search"
        params = {"name": city_name, "count": 1, "language": "ru", "format": "json"}
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if data.get("results"):
            r = data["results"][0]
            return r["latitude"], r["longitude"], r.get("name", city_name)
        return None, None, None
    except Exception:
        return None, None, None


def fetch_weather(lat, lon, hourly_vars=None, daily_vars=None, forecast_days=3):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "timezone": "auto",
        "current_weather": True,
        "forecast_days": forecast_days
    }
    if hourly_vars:
        params["hourly"] = ",".join(hourly_vars) if isinstance(hourly_vars, list) else hourly_vars
    if daily_vars:
        params["daily"] = ",".join(daily_vars) if isinstance(daily_vars, list) else daily_vars
    
    response = requests.get(url, params=params, timeout=20)
    return response.json()


def format_weather_code(code):
    try:
        return weather_code_translations.get(int(code), "Неизвестно")
    except (ValueError, TypeError):
        return "Неизвестно"


async def getWeather(city, mode):
    result = ""
    
    try:
        lat, lon, city_name = get_coordinates(city)
        if lat is None:
            result = "Город не найден"
            showcaseLabel.configure(text=result)
            return
        
        mode_lower = mode.lower().strip()
        
        if any(m in mode_lower for m in [m.lower() for m in modes_oneTemp]):
            data = fetch_weather(lat, lon)
            current = data.get("current_weather", {})
            date_str = datetime.now().strftime("%d/%m/%Y")
            temp = current.get("temperature", "N/A")
            result = f"Температура за {date_str}:\n{temp}°C"
        
        elif any(m in mode_lower for m in [m.lower() for m in modes_day]):
            data = fetch_weather(
                lat, lon,
                hourly_vars=["temperature_2m", "relative_humidity_2m", "wind_speed_10m", "weather_code"]
            )
            current = data.get("current_weather", {})
            hourly = data.get("hourly", {})

            times = hourly.get("time", [])
            now_str = datetime.now().strftime("%Y-%m-%dT%H")
            idx = next((i for i, t in enumerate(times) if t.startswith(now_str)), 0)
            
            date_str = datetime.now().strftime("%d/%m/%Y")
            result = f"Погода за {date_str}:\n"
            result += f"Температура: {current.get('temperature', 'N/A')}°C\n"
            result += f"Влажность: {hourly.get('relative_humidity_2m', ['N/A'])[idx]}%\n"
            result += f"Ветер: {current.get('windspeed', 'N/A')} м/с\n"
            result += f"Условия: {format_weather_code(current.get('weathercode', 0))}"
        
        elif any(m in mode_lower for m in [m.lower() for m in modes_3DayForecast]):
            data = fetch_weather(
                lat, lon,
                hourly_vars=["temperature_2m", "weather_code"],
                daily_vars=["weather_code", "temperature_2m_max", "temperature_2m_min"],
                forecast_days=3
            )
            
            daily = data.get("daily", {})
            hourly = data.get("hourly", {})
            h_times = hourly.get("time", [])
            
            result = "Прогноз за 3 дня:\n\n"
            
            for i in range(min(3, len(daily.get("time", [])))):
                day_date = daily["time"][i] 
                date_obj = datetime.strptime(day_date, "%Y-%m-%d")
                date_str = date_obj.strftime("%d/%m/%Y")
                
                result += f" {date_str}:\n"
                result += f"   {daily['temperature_2m_min'][i]}°C ... {daily['temperature_2m_max'][i]}°C\n"
                result += f"  {format_weather_code(daily['weather_code'][i])}\n"
                
                # Show first 6 hours of this day
                for j, h_time in enumerate(h_times):
                    if h_time.startswith(day_date):
                        hour = h_time.split("T")[1].split(":")[0]
                        if int(hour) >= 6:  # Limit to 00:00–05:00
                            break
                        temp = hourly["temperature_2m"][j]
                        code = hourly["weather_code"][j]
                        result += f"  {hour}:00 — {temp}°C, {format_weather_code(code)}\n"
                result += "\n"
        
        else:
            result = "Неизвестный режим. Доступные варианты:\n"
            result += '   • "сегодня" — полная погода за сегодня\n'
            result += '   • "температура" — только температура\n'
            result += '   • "прогноз" — прогноз на 3 дня'
            
    except requests.exceptions.Timeout:
        result = "Тайм-аут запроса"
    except requests.exceptions.ConnectionError:
        result = "Ошибка сети"
    except Exception as e:
        result = f"Ошибка: {str(e)}"
    
    showcaseLabel.configure(text=result)

def run_weather_task():
    city = entry1.get().strip()
    mode = optionmenu.get()
    if not city:
        showcaseLabel.configure(text="!Введите название города!")
        return
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(getWeather(city, mode))
    loop.close()


customtkinter.set_appearance_mode("dark")
customtkinter.set_default_color_theme("dark-blue")


def gui():
    global root, frame, entry1, optionmenu, showcaseLabel
    
    root = customtkinter.CTk()
    root.geometry("500x780")
    root.title("Прогноз погоды")

    frame = customtkinter.CTkFrame(master=root)
    frame.pack(pady=20, padx=60, fill="both", expand=True)

    label = customtkinter.CTkLabel(master=frame, text="Прогноз погоды", font=("Times New Roman", 18))
    label.pack(pady=12, padx=10)

    entry1 = customtkinter.CTkEntry(master=frame, placeholder_text="Город")
    entry1.pack(pady=12, padx=10)
    entry1.bind("<Return>", lambda e: threading.Thread(target=run_weather_task, daemon=True).start())

    optionmenu = customtkinter.CTkOptionMenu(
        master=frame,
        values=["Прогноз сегодня", "Температура сегодня", "Прогноз на 3 дня"]
    )
    optionmenu.pack(pady=12, padx=10)

    button = customtkinter.CTkButton(
        master=frame,
        text="Сформировать прогноз",
        command=lambda: threading.Thread(target=run_weather_task, daemon=True).start()
    )
    button.pack(pady=12, padx=10)

    showcaseLabel = customtkinter.CTkLabel(master=frame, text="", justify="left", anchor="w")
    showcaseLabel.pack(pady=12, padx=10, fill="both", expand=True)
    
    root.mainloop()


if __name__ == "__main__":
    gui()
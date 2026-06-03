import python_weather
import asyncio
from translate import Translator
import time
import customtkinter
import threading


translator = Translator(to_lang="ru")
modes_day = ["сегодня", "день", "погоа сегодня", "седня", "1", "прогноз сегодня"]
modes_oneTemp = ["температура", "темп", "температ", "температура дня", "2", "температура сегодня"]
modes_3DayForecast = ["три дня", "три", "прогноз на 3 дня", "прогноз", "прогноз за 3 дня", "3"]

translations = [["sunny","Низкая"], ["partly cloudy","Переменная"], ["cloudy","Облака"], ["light showers","Кратковременные осадки"], ["light rain","Легкий дождь"], ["heavy rain","Сильный дождь"]]

async def getWeather(city, mode):
  result = ""

  try:
    async with python_weather.Client(unit=python_weather.METRIC) as client:
        try:
            weather = await client.get(city)
            
            if (modes_oneTemp.count(mode.lower()) > 0):
                result = "Температура за " + str(weather.datetime.day) +"/" + str(weather.datetime.month) +"/"+ str(weather.datetime.year) + ": \n"
                result += str(weather.temperature) + " C"
            
            elif (modes_day.count(mode.lower()) > 0):
                result = "Погода за " + str(weather.datetime.day) +"/" + str(weather.datetime.month) +"/"+ str(weather.datetime.year) + ": \n"
                result += "Температура: " + str(weather.temperature) + "C \n" 
                result += "Влажность: " + str(weather.humidity) + "% \n" 
                result += "Ветер: " + str(weather.wind_speed) + "м/с \n" 
            
            elif(modes_3DayForecast.count(mode.lower()) > 0):
                result = "Прогноз за 3 дня: "      
                for daily in weather:
                    result += str(daily.date.day) + "/" + str(daily.date.month) + "/" + str(daily.date.year) + ", "
                result = result[:-2]
                result += ": \n \n"

                for daily in weather:
                    result += " "  + str(daily.date.day) + "/" + str(daily.date.month) +"/" + str(daily.date.year) + ": \n"
                    for hourly in daily:
                        result += "     " + str(hourly.time.hour) + ":00" + " : " + str(hourly.temperature) + "°C, Облачность: " + translate(str(hourly.kind)) + "\n"
                        print(translate(str(hourly.kind)))
                    result += "\n"
            else:
                result = "Неизвестный режим прогноза, текущий функционал: \n"
                result += "   \"сегодня\" - прогноз за текущую дату \n"
                result += "   \"температура\" - температура за текущую дату \n"
                result += "   \"прогноз\" - прогноз за 3 дня \n"
        

        except python_weather.errors.RequestError:
            result = "Некорректный город (" + python_weather.errors.RequestError.ToString() + ")"
  except:
      result = "Ошибка сети"
  showcaseLabel.configure(text=result)

customtkinter.set_appearance_mode("dark")
customtkinter.set_default_color_theme("dark-blue")

global root

def translate(word):
    res = "Нормально"
    for pair in translations:
        if word.lower().count(pair[0])>0:
            res = pair[1]
    return res

async def print_weather():
    city = entry1.get()
    mode = optionmenu.get() 

    try:
        await asyncio.wait_for(getWeather(city, mode), timeout=20.0)
    except TimeoutError:
        print('timeout!')
        showcaseLabel.configure(text="Ошибка")

def gui():

    root = customtkinter.CTk()
    root.geometry("500x780")

    global showcaseLabel

    #region Interface
    global frame
    frame= customtkinter.CTkFrame(master=root)
    frame.pack(pady=20,padx=60,fill="both",expand=True)

    label = customtkinter.CTkLabel(master=frame, text="Прогноз погоды", font=("Times New Roman",18))
    label.pack(pady=12,padx=10)

    global entry1
    entry1 = customtkinter.CTkEntry(master=frame, placeholder_text="Город")
    entry1.pack(pady=12,padx=10)

    global optionmenu 
    optionmenu = customtkinter.CTkOptionMenu(master=frame, values=["Прогноз сегодня", "Температура сегодня", "Прогноз на 3 дня"])
    optionmenu.pack(pady=12,padx=10) 

    button = customtkinter.CTkButton(master=frame, text="Сформировать прогноз", command=lambda: asyncio.run(print_weather()))
    button.pack(pady=12,padx=10)

    showcaseLabel = customtkinter.CTkLabel(master=frame, text="",)
    showcaseLabel.pack(pady=12,padx=10)
    root.mainloop()

gui()

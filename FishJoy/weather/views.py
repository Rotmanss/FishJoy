from django.shortcuts import render
import requests
import datetime

from spots.geocoding import geocode, is_google_maps_link
from spots.utils import DataMixin


def weather(request):
    mixin = DataMixin()
    context = mixin.get_user_context(title='Weather')

    location = request.GET.get('loca', '')

    result = geocode(location)
    if result is None:
        return render(request, 'weather/weather.html', context={**context, 'title': 'Weather', 'location': location,
                                                                'error': True})

    latitude, longitude, place = result
    # Show the user's own text unless it is a raw link
    title = place if is_google_maps_link(location) else location

    # API to get current weather on this location
    key = 'd821be5ae077c5a1b9ac770bd9eb4977'
    url = 'https://api.openweathermap.org/data/2.5/weather'

    params = {'lat': latitude, 'lon': longitude, 'appid': key, 'units': 'metric'}

    try:
        r = requests.get(url=url, params=params, timeout=10)
    except requests.RequestException:
        r = None
    if r is None or r.status_code != 200:
        return render(request, 'weather/weather.html', context={**context, 'title': 'Weather', 'location': location,
                                                                'error': True})

    res = r.json()

    description = res['weather'][0]['description']
    icon = res['weather'][0]['icon']
    temp = res['main']['temp']
    pressure = res['main']['pressure']
    humidity = res['main']['humidity']
    wind = res['wind']['speed']
    day = datetime.date.fromtimestamp(res['dt']).strftime('%B %d %Y %I %p')

    # API to get weather forecast on this location
    url = 'https://api.openweathermap.org/data/2.5/forecast'

    try:
        r = requests.get(url=url, params=params, timeout=10)
    except requests.RequestException:
        r = None
    if r is None or r.status_code != 200:
        return render(request, 'weather/weather.html', context={**context, 'title': 'Weather', 'location': location,
                                                                'error': True})

    res = r.json()

    forecast = []
    for i in res['list'][:24:2]:
        forecast.append({
            'time': datetime.datetime.fromtimestamp(i['dt']).strftime('%B %d %Y %I %p'),
            'temp': i['main']['temp'],
            'wind': i['wind']['speed'],
            'icon': i['weather'][0]['icon'],
            'description': i['weather'][0]['description'],
        })

    context = {
        **context,
        'description': description,
        'icon': icon,
        'temp': temp,
        'day': day,
        'location': title,
        'pressure': pressure,
        'humidity': humidity,
        'wind': wind,
        'forecasts': forecast,
    }
    return render(request, 'weather/weather.html', context=context)

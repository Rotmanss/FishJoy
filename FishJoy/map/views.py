from django.shortcuts import render
import folium

from spots.geocoding import geocode
from spots.utils import DataMixin


def map_app(request):
    mixin = DataMixin()
    context = mixin.get_user_context(title='Map')

    location = request.GET.get('spot', '')

    result = geocode(location)
    if result is None:
        return render(request, 'map/map.html', context={**context, 'title': 'Map', 'location': location, 'error': True})

    latitude, longitude, place = result

    map = folium.Map(location=[latitude, longitude], zoom_start=13, tiles=None)
    folium.TileLayer(
        tiles='https://tile.openstreetmap.org/{z}/{x}/{y}.png',
        attr='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        name='OpenStreetMap',
        max_zoom=19,
        # OSM tile policy requires a Referer; Django's default Referrer-Policy (same-origin) strips it
        referrerPolicy='strict-origin-when-cross-origin',
    ).add_to(map)
    folium.Marker([latitude, longitude], tooltip='Click for more', popup=place).add_to(map)

    map = map._repr_html_()
    context = {**context, 'map': map, 'error': False}

    return render(request, 'map/map.html', context=context)

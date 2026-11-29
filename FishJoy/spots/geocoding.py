"""Resolve a spot location (address or Google Maps link) to coordinates."""
import hashlib
import re
from urllib.parse import unquote_plus, urljoin, urlparse

import requests
from django.core.cache import cache

NOMINATIM_URL = 'https://nominatim.openstreetmap.org/search'
# Nominatim usage policy requires an identifying User-Agent
HEADERS = {'User-Agent': 'FishJoy/1.0 (romanromapev@gmail.com)'}
TIMEOUT = 10
MAX_REDIRECTS = 5
CACHE_TTL = 60 * 60 * 24

GOOGLE_HOST_RE = re.compile(r'^((www|maps)\.)?google\.[a-z]{2,3}(\.[a-z]{2})?$')
SHORT_LINK_HOSTS = {'maps.app.goo.gl', 'goo.gl'}

# Ordered by precision: place pin, explicit query, map viewport centre
COORD_PATTERNS = [
    re.compile(r'!3d(-?\d+(?:\.\d+)?)!4d(-?\d+(?:\.\d+)?)'),
    re.compile(r'[?&](?:q|query|ll|destination)=(-?\d+(?:\.\d+)?)(?:,|%2C)\s*(-?\d+(?:\.\d+)?)'),
    re.compile(r'/place/(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)'),
    re.compile(r'@(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)'),
]
PLACE_NAME_RE = re.compile(r'/place/([^/@?]+)')


def _is_google_url(url):
    parsed = urlparse(url)
    host = (parsed.hostname or '').lower()
    return parsed.scheme in ('http', 'https') and (host in SHORT_LINK_HOSTS or bool(GOOGLE_HOST_RE.match(host)))


def is_google_maps_link(text):
    return _is_google_url(text.strip())


def _coords_from_url(url):
    for pattern in COORD_PATTERNS:
        match = pattern.search(url)
        if match:
            lat, lon = float(match.group(1)), float(match.group(2))
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                return lat, lon
    return None


def _place_name_from_url(url):
    match = PLACE_NAME_RE.search(url)
    if not match:
        return None
    return unquote_plus(match.group(1)).strip() or None


def _expand_short_link(url):
    """Follow redirects manually, only within Google domains, until coordinates appear."""
    for _ in range(MAX_REDIRECTS):
        if _coords_from_url(url) or urlparse(url).hostname not in SHORT_LINK_HOSTS:
            return url
        response = requests.get(url, allow_redirects=False, timeout=TIMEOUT, headers=HEADERS)
        next_url = response.headers.get('Location')
        if not next_url:
            return url
        next_url = urljoin(url, next_url)
        if not _is_google_url(next_url):
            return url
        url = next_url
    return url


def _search_nominatim(query):
    response = requests.get(
        NOMINATIM_URL,
        params={'q': query, 'format': 'jsonv2', 'limit': 1},
        headers=HEADERS,
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    results = response.json()
    if not results:
        return None
    first = results[0]
    return float(first['lat']), float(first['lon']), first['display_name']


def _normalize_address(text):
    # "Suholucha. Kyiv region. Ukraine." -> "Suholucha, Kyiv region, Ukraine"
    return re.sub(r'\s*\.\s+', ', ', text).strip(' .,')


def _resolve(location):
    if is_google_maps_link(location):
        url = _expand_short_link(location.strip())
        name = _place_name_from_url(url)
        coords = _coords_from_url(url)
        if coords:
            return coords[0], coords[1], name or f'{coords[0]:.5f}, {coords[1]:.5f}'
        return _search_nominatim(name) if name else None

    return _search_nominatim(_normalize_address(location))


def geocode(location):
    """Return (latitude, longitude, label) or None if the location cannot be resolved."""
    if not location or not location.strip():
        return None

    cache_key = 'geocode:' + hashlib.sha256(location.strip().encode()).hexdigest()
    cached = cache.get(cache_key)
    if cached is not None:
        return cached or None

    try:
        result = _resolve(location)
    except (requests.RequestException, ValueError, KeyError):
        return None

    # Cache misses too (as False) to respect Nominatim's rate limit
    cache.set(cache_key, result or False, CACHE_TTL)
    return result

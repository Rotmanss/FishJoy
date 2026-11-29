from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase

from spots import geocoding

FULL_LINK = ('https://www.google.com/maps/place/Zielona+Latarnia+Falochron+Zachodni+Nowy+Port/'
             '@54.4113824,18.65612,1109m/data=!3m1!1e3!4m6!3m5!1s0x0:0x0!8m2!3d54.4109213!4d18.6590717')


class GeocodingTest(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_detects_google_links(self):
        self.assertTrue(geocoding.is_google_maps_link('https://maps.app.goo.gl/abc'))
        self.assertTrue(geocoding.is_google_maps_link('https://www.google.pl/maps/@1,2,3z'))
        self.assertFalse(geocoding.is_google_maps_link('https://google.com.evil.example/maps'))
        self.assertFalse(geocoding.is_google_maps_link('Gdansk, Przytulna 48'))

    def test_full_link_prefers_place_pin(self):
        lat, lon, label = geocoding.geocode(FULL_LINK)
        self.assertAlmostEqual(lat, 54.4109213)
        self.assertAlmostEqual(lon, 18.6590717)
        self.assertEqual(label, 'Zielona Latarnia Falochron Zachodni Nowy Port')

    def test_query_link(self):
        lat, lon, _ = geocoding.geocode('https://maps.google.com/?q=50.45,30.52')
        self.assertEqual((lat, lon), (50.45, 30.52))

    @mock.patch('spots.geocoding.requests.get')
    def test_short_link_is_expanded(self, get):
        get.return_value = mock.Mock(headers={'Location': FULL_LINK})
        lat, lon, _ = geocoding.geocode('https://maps.app.goo.gl/yxfyd41r1YMJxsDz6')
        self.assertAlmostEqual(lat, 54.4109213)
        self.assertEqual(get.call_count, 1)

    @mock.patch('spots.geocoding.requests.get')
    def test_short_link_does_not_follow_foreign_redirect(self, get):
        get.return_value = mock.Mock(headers={'Location': 'http://169.254.169.254/latest'})
        self.assertIsNone(geocoding.geocode('https://maps.app.goo.gl/xyz'))
        self.assertEqual(get.call_count, 1)

    @mock.patch('spots.geocoding.requests.get')
    def test_address_uses_nominatim(self, get):
        get.return_value = mock.Mock(json=lambda: [{'lat': '68.8', 'lon': '16.54', 'display_name': 'Harstad'}])
        self.assertEqual(geocoding.geocode('Harstad, Norway.'), (68.8, 16.54, 'Harstad'))
        self.assertEqual(get.call_args.kwargs['params']['q'], 'Harstad, Norway')

    @mock.patch('spots.geocoding.requests.get')
    def test_not_found(self, get):
        get.return_value = mock.Mock(json=lambda: [])
        self.assertIsNone(geocoding.geocode('Nowhere at all'))

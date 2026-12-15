from io import BytesIO
from unittest import TestCase
from zipfile import ZipFile
from oferta import calcular


def feed(**extra):
    files = dict(calendar="service_id,start_date,end_date,monday\nA,20230101,20231231,1",
                 trips="service_id,trip_id\nA,01\nB,02",
                 stop_times="trip_id,stop_id,pickup_type,departure_time\n01,001,,25:00:00\n01,002,1,25:10:00\n02,003,0,10:00:00")
    stream = BytesIO()
    with ZipFile(stream, "w") as z:
        for name, data in {**files, **extra}.items():
            z.writestr(name + ".txt", data)
    return stream


class Oferta(TestCase):
    def test_lunes(self):
        self.assertEqual(calcular(feed(), "2023-05-29"), {"001": 1})
        self.assertEqual(calcular(feed(), "2024-05-27"), {})

    def test_excepcion(self):
        f = feed(calendar_dates="service_id,date,exception_type\nA,20230529,2\nB,20230529,1")
        self.assertEqual(calcular(f, "2023-05-29"), {"003": 1})

    def test_frecuencias(self):
        with self.assertRaises(ValueError):
            calcular(feed(frequencies="trip_id\n01"), "2023-05-29")

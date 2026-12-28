import unittest

from scripts import informe_condicionantes as ic


class TestLicenciasProducto(unittest.TestCase):
    """El informe se vende: no puede leer capas con licencia distinta de «si»."""

    def test_solo_pasa_licencia_si(self):
        capas = [
            {'capa': 'red-natura'},
            {'capa': 'plantas'},
            {'capa': 'l400'},
            {'capa': 'rara'},
        ]
        frescura = {
            'red-natura': {'licencia_estado': 'si', 'licencia': 'CC BY 4.0'},
            'plantas': {'licencia_estado': 'no', 'licencia': 'Aviso legal REE §5'},
            'l400': {'licencia_estado': 'si', 'licencia': 'ODbL 1.0'},
            'rara': {'licencia_estado': 'pendiente', 'licencia': 'sin evaluar'},
        }
        vistas, excluidas = ic.filtrar_por_licencia(capas, frescura)
        self.assertEqual([c['capa'] for c, _ in vistas], ['red-natura', 'l400'])
        self.assertEqual([e[0] for e in excluidas], ['plantas', 'rara'])

    def test_capa_sin_frescura_no_se_descarta_por_error(self):
        vistas, excluidas = ic.filtrar_por_licencia([{'capa': 'sin-ficha'}], {})
        self.assertEqual(len(vistas), 1)
        self.assertEqual(excluidas, [])


if __name__ == '__main__':
    unittest.main()

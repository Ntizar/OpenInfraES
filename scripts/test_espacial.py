import json
import unittest
from pathlib import Path
from scripts import mcp_openinfra as mcp, chat_web

class Espacial(unittest.TestCase):
    def test_pilotos(self):
        for name in ('BR1','SE833','159','E5'):
            self.assertIn('es.movilidad.espacial',chat_web.nombres_para('Acceso a '+name))
            row=mcp.t_movilidad_espacial(dict(linea=name))['structuredData']
            self.assertTrue(row['reservada'])
            pop=list(row['residentes_por_metro'].values())
            self.assertEqual(sorted(pop),pop)
            self.assertEqual(pop[-1],row['poblacion'])
        self.assertTrue(mcp.t_movilidad_espacial(dict(linea='../'))['isError'])

    def test_reserva(self):
        data=json.loads((Path(__file__).resolve().parents[1]/'historico/espacial/resumen.json').read_bytes())
        rows=[data['lineas'][k] for k in data['reserva']]
        for model in ('simple','espacial'):
            self.assertEqual(len(data['lineas'])-len(rows),data['pruebas'][model]['cruzada']['n'])
            w=100*sum(abs(r['real']-r[model]) for r in rows)/sum(r['real'] for r in rows)
            self.assertAlmostEqual(w,data['pruebas'][model]['reservadas']['wape'],delta=.1)

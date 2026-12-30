"""Paridad entre el simulador estático y es.movilidad.linea."""
from pathlib import Path
import json
import shutil
import subprocess
import unittest

from scripts import linea_od

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('node'), 'Se necesita Node para ejecutar el modelo web')
class Comparador(unittest.TestCase):
    def test_paridad(self):
        for paradas, cobertura, plazas in [
            (['7911','7902','7903','7904','7915'],30,70),
            (['7919','7913','7903','7901'],100,15),
            (['7901','7903','7913','7919'],0,120)
        ]:
            args=dict(paradas=paradas,cobertura=cobertura,plazas=plazas)
            ref=linea_od.simular(args)
            js="""
              const {corredor}=require('./historico/motor-comparador.js');
              const read=k=>require('./historico/'+k+'.json');
              const data={zonas:read('movilidad-madrid').zonas,ajuste:read('od/ajuste'),
                rutas:read('od/rutas-od'),dias:[18,19,20].map(n=>read('od/2025-03-'+n))};
              const r=corredor(data,JSON.parse(process.argv[1]),JSON.parse(process.argv[2]));
              console.log(JSON.stringify(r));
            """
            web=json.loads(subprocess.check_output(['node','-e',js,json.dumps(paradas),
                                                  json.dumps(ref['parametros'])],cwd=ROOT))
            for k in ('capacidad','viajeros','vehiculos','demanda'):
                self.assertAlmostEqual(ref[k],web[k],places=6)
            self.assertEqual(len(web['carga']),len(paradas)-1)
            for a,b in zip(web['carga'],ref['carga']):
                self.assertLessEqual(a,web['capacidad']+1e-8)
                self.assertAlmostEqual(a,b,places=6)

import unittest
from pathlib import Path
from scripts.lectura_capas import insertar, leer_inventario
from scripts.cifras import leer_array_capas


class PruebaInventario(unittest.TestCase):
    def test_ignora_comentarios_y_propiedades_internas(self):
        html = '''const CAPAS = [
            /* {id:"falsa"} */
            {id:"real", grupo:"Red", label:"}; ]; https://ign.es",
             filtro:f => { const x = [1,2]; return x.includes(f.n); },
             etiquetas:{id:"interno", inspireid:"falsa", label:"otra", fichero:"falso", on:true},
             nota:"// aquí no acaba", on:false}, // comentario
            {id:"otra", servicioArcgis:3, on:true}
        ]; const otro = [{id:"ajena"}];'''
        a, b = leer_array_capas(html)
        self.assertEqual(a, dict(id="real", grupo="Red", fichero=None, tipo="", arcgis=False, on=False))
        self.assertEqual(b["id"], "otra")
        self.assertTrue(b["arcgis"] and b["on"])
        self.assertEqual(leer_inventario(html).filas[0]["label"], "}; ]; https://ign.es")

    def test_rechaza_huecos_cierres_y_duplicados(self):
        for literal in ('[,]', '[{id:"a"}, /* nota */,]', '[{id:"a"}', '[{}]', '[{id:"a"]'):
            with self.subTest(literal=literal), self.assertRaises(ValueError):
                leer_inventario("const CAPAS = " + literal)
        html = 'const CAPAS = [{id:"a"}];'
        with self.assertRaises(ValueError):
            insertar(html, leer_inventario(html), ['{id:"a"}'])

    def test_insercion_no_modifica_otro_codigo(self):
        for literal in ('', '{id:"a"},', '{id:"a"} /* fin */', '{id:"a"} // texto\n'):
            html = 'const CAPAS = [' + literal + ']; const texto = "*/,";'
            inventario = leer_inventario(html)
            nuevo = insertar(html, inventario, ['{id:"b"}'])
            self.assertTrue(nuevo.endswith(']; const texto = "*/,";'))
            self.assertEqual(leer_inventario(nuevo).filas[-1]["id"], "b")

    def test_inventario_del_repositorio(self):
        html = (Path(__file__).resolve().parents[1] / "visor-inventario.js").read_text(encoding="utf-8")
        filas = leer_inventario(html).filas
        self.assertTrue(filas)
        self.assertEqual(len(filas), len({c["id"] for c in filas}))

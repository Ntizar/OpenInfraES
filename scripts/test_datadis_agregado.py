import unittest
from scripts.datadis_agregado import paginas


class Prueba(unittest.TestCase):
    def test_paginas(self):
        datos = [{'v':0},{'v':2},{'v':3}]
        self.assertEqual(list(paginas(lambda n,l:datos[n*l:(n+1)*l],2)), datos)

    def test_rechazos(self):
        for consulta in [lambda n,l:[{'v':1}],lambda n,l:[],
                         lambda n,l:{'content':[{'a':0}],'totalElements':9,'last':True}]:
            with self.assertRaises(ValueError):
                list(paginas(consulta,1))

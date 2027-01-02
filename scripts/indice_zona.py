"""Filtro espacial previo. Se conserva el orden para que la paginación sea estable."""
from math import floor


def rejilla(bbox):
    return tuple(floor(x * 10) for x in bbox)


class Indice:
    def __init__(self, filas):
        self.filas = filas
        self.celdas = {}
        self.extensas = []
        for i, (bbox, _, _) in enumerate(filas):
            x, y, este, norte = rejilla(bbox)
            if (este-x+1)*(norte-y+1) > 32:
                self.extensas.append(i)
                continue
            for a in range(x, este+1):
                for b in range(y, norte+1):
                    self.celdas.setdefault((a,b), []).append(i)

    def candidatos(self, bbox):
        x, y, este, norte = rejilla(bbox)
        if (este-x+1)*(norte-y+1) > len(self.celdas):
            return self.filas
        indices = set(self.extensas)
        for a in range(x, este+1):
            for b in range(y, norte+1):
                indices.update(self.celdas.get((a,b), ()))
        return (self.filas[i] for i in sorted(indices))

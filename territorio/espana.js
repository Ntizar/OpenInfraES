// Catálogo provincial. Agrupa las 52 provincias por comunidad autónoma para el selector.
function agruparProvincias(catalogo) {
  const groups = new Map()
  for (const p of catalogo.provincias) {
    if (!groups.has(p.ccaa)) groups.set(p.ccaa, { name: p.ccaa, provincias: [] })
    groups.get(p.ccaa).provincias.push(p)
  }
  for (const g of groups.values()) g.provincias.sort((a, b) => a.nombre.localeCompare(b.nombre, 'es'))
  return [...groups].sort(([a], [b]) => a.localeCompare(b, 'es'))
}

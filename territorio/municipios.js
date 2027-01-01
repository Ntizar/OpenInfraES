// Adaptador municipal y provincial. Mantiene separadas las cifras de distrito, municipio y provincia.
let complementoMunicipal
function cargarComplemento(leer) {
  return complementoMunicipal ||= leer('complemento.json').catch(() => {
    complementoMunicipal = null
    return null
  })
}

function municipales(cfg, geo, table, results, complemento) {
  const metrics = {}
  const add = (grupo, name, unit, fn, note) => { metrics[name] = [unit, fn, note, grupo] }
  const transport = 'Inventario NAP. Puntos dentro del término según cartografía simplificada. Cero indica ausencia de registros asignados, no ausencia de servicio. Una estación y un acceso de San Fernando quedan fuera del contorno.'
  const electionNote = 'Municipales del 28 de mayo de 2023 · RTVE / Interior. El margen usa votos válidos y se omite si los votos por listas no cuadran.'
  const popNote = 'Perfil municipal MITECO 2023. Las tasas usan población de 2023 como referencia.'
  const dgt = 'DGT 2024 · Cinco municipios sin información. Los recuentos no miden el riesgo individual por viaje.'
  const padron = 'INE · padrón municipal 2025.'
  const sepe = 'SEPE · último día del mes de referencia (2026).'
  const censo = 'Censo de Población. Ocupados de 16 y más años.'
  const cols = new Set(table.campos)
  const seen = new Set()
  if (cols.size !== table.campos.length || Object.keys(table.filas).length !== cfg.municipios) throw Error('Tabla incoherente')
  for (const f of geo.features) {
    const code = String(f.properties[cfg.clave]).padStart(5, '0')
    if (!/^\d{5}$/.test(code) || seen.has(code)) throw Error('Código INE inválido o repetido ' + code)
    seen.add(code)
    const values = table.filas[code]
    if (!values || values.length !== table.campos.length) throw Error(code)
    const p = f.properties = Object.fromEntries(table.campos.map((k, i) => [k, values[i]]))
    p.codigo = code
    if (results) {
      const e = p.e = results[code]
      e.ranking = [...e.partidos].sort((a, b) => b[2] - a[2])
      e.comparable = e.ranking.reduce((a, b) => a + b[2], 0) === e.emitidos - e.blancos - e.nulos
    }
  }
  if (geo.features.length !== cfg.municipios) throw Error('Cobertura')
  const per10 = (grupo, title, field, note) => add(grupo, title + ' / 10.000 hab.', 'Por 10 mil',
    p => p[field] == null || !p.poblacion_2023 ? null : 10000 * p[field] / p.poblacion_2023,
    note + ' Base demográfica de 2023.')

  if (cols.has('poblacion')) add('Demografía', 'Población 2025', 'Hab.', p => p.poblacion, padron)
  if (cols.has('poblacion_2023')) add('Demografía', 'Población 2023', 'Hab.', p => p.poblacion_2023, popNote)
  if (cols.has('variacion_pob_14_23')) add('Demografía', 'Variación de población 2014–23', '%', p => p.variacion_pob_14_23, popNote)
  if (cols.has('poblacion') && cols.has('area_km2')) add('Demografía', 'Densidad 2025', 'Hab./km²', p => p.area_km2 ? p.poblacion / p.area_km2 : null, 'Calculada con el padrón de 2025 y la superficie municipal.')
  if (cols.has('densidad_hab_km2')) add('Demografía', 'Densidad 2023', 'Hab./km²', p => p.densidad_hab_km2, popNote)
  if (cols.has('edad_media')) add('Demografía', 'Edad media', 'Años', p => p.edad_media, popNote)
  if (cols.has('porc_mayores_65')) add('Demografía', 'Mayores de 65 años', '%', p => p.porc_mayores_65, popNote)
  if (cols.has('porc_extranjeros')) add('Demografía', 'Población extranjera', '%', p => p.porc_extranjeros, popNote)
  if (cols.has('area_km2')) add('Territorio', 'Superficie', 'km²', p => p.area_km2, 'Superficie del término municipal.')

  if (cols.has('renta_neta_media')) add('Economía y empleo', 'Renta neta media', '€', p => p.renta_neta_media, 'MITECO 2023 · renta neta media.')
  if (cols.has('afiliados_por_mil')) add('Economía y empleo', 'Afiliados por mil hab.', '‰', p => p.afiliados_por_mil, popNote)
  if (cols.has('afiliados')) add('Economía y empleo', 'Afiliación · dic. 2025', 'Personas', p => p.afiliados, 'Seguridad Social · último día de diciembre.')
  if (cols.has('paro_por_mil')) add('Economía y empleo', 'Paro por mil hab.', '‰', p => p.paro_por_mil, popNote)
  if (cols.has('paro_total')) add('Economía y empleo', 'Parados registrados', 'Personas', p => p.paro_total, sepe)
  if (cols.has('paro_por_1000_hab')) add('Economía y empleo', 'Parados por 1.000 hab.', '‰', p => p.paro_por_1000_hab, sepe)
  if (cols.has('paro_h_joven')) add('Economía y empleo', 'Hombres parados menores de 25', 'Personas', p => p.paro_h_joven, sepe)
  if (cols.has('paro_m_joven')) add('Economía y empleo', 'Mujeres paradas menores de 25', 'Personas', p => p.paro_m_joven, sepe)
  if (cols.has('paro_agricultura')) add('Economía y empleo', 'Parados en agricultura y pesca', 'Personas', p => p.paro_agricultura, sepe)
  if (cols.has('paro_industria')) add('Economía y empleo', 'Parados en industria', 'Personas', p => p.paro_industria, sepe)
  if (cols.has('paro_construccion')) add('Economía y empleo', 'Parados en construcción', 'Personas', p => p.paro_construccion, sepe)
  if (cols.has('paro_servicios')) add('Economía y empleo', 'Parados en servicios', 'Personas', p => p.paro_servicios, sepe)
  if (cols.has('ocupados')) add('Economía y empleo', 'Ocupados', 'Personas', p => p.ocupados, censo)
  for (const [field, title] of [['pct_agrario', 'Ocupados en agricultura y pesca'], ['pct_industria', 'Ocupados en industria'], ['pct_construccion', 'Ocupados en construcción'], ['pct_servicios', 'Ocupados en servicios']])
    if (cols.has(field)) add('Economía y empleo', title, '%', p => p[field], censo + ' Porcentaje sobre el total de ocupados del municipio.')
  if (cols.has('explotaciones_agricolas')) add('Economía y empleo', 'Explotaciones agrícolas', 'Expl.', p => p.explotaciones_agricolas, popNote)
  if (cols.has('explotaciones_ganaderas')) add('Economía y empleo', 'Explotaciones ganaderas', 'Expl.', p => p.explotaciones_ganaderas, popNote)

  if (cols.has('compraventas')) add('Vivienda y turismo', 'Compraventas 2025', 'Viviendas', p => p.compraventas, 'Suma de los cuatro trimestres.')
  if (cols.has('nueva')) add('Vivienda y turismo', 'Compraventas de vivienda nueva 2025', 'Viviendas', p => p.nueva, 'Suma de los cuatro trimestres.')
  if (cols.has('usada')) add('Vivienda y turismo', 'Compraventas de vivienda usada 2025', 'Viviendas', p => p.usada, 'Suma de los cuatro trimestres.')
  if (cols.has('viv_turisticas')) add('Vivienda y turismo', 'Viviendas turísticas', 'Viviendas', p => p.viv_turisticas, 'INE · registro de viviendas con fines turísticos.')
  if (cols.has('plazas_turisticas')) add('Vivienda y turismo', 'Plazas turísticas', 'Plazas', p => p.plazas_turisticas, 'INE · plazas en viviendas con fines turísticos.')
  if (cols.has('pct_viv_turisticas')) add('Vivienda y turismo', 'Viviendas turísticas / censadas', '%', p => p.pct_viv_turisticas, 'INE · porcentaje sobre viviendas censadas.')
  if (cols.has('plazas_por_vivienda')) add('Vivienda y turismo', 'Plazas por vivienda turística', 'Plazas', p => p.plazas_por_vivienda, 'INE · plazas medias por vivienda con fines turísticos.')

  if (cols.has('cercanias')) { add('Transporte', 'Cercanías · puntos NAP', 'Puntos', p => p.cercanias, transport); per10('Transporte', 'Cercanías', 'cercanias', transport) }
  if (cols.has('metro')) { add('Transporte', 'Metro · estaciones', 'Puntos', p => p.metro, transport); per10('Transporte', 'Metro', 'metro', transport) }
  if (cols.has('accesos_metro')) add('Transporte', 'Metro · accesos', 'Puntos', p => p.accesos_metro, transport)
  if (cols.has('km_aeropuerto')) add('Transporte', 'Distancia de referencia viaria', 'km', p => p.km_aeropuerto, 'MITECO 2023 · campo tipo_atp_at. El fichero original contiene referencias viarias. Pendiente de validar la definición exacta.')

  if (cols.has('farmacias')) { add('Sanidad y servicios', 'Farmacias', 'Locales', p => p.farmacias, popNote); per10('Sanidad y servicios', 'Farmacias', 'farmacias', popNote) }
  if (cols.has('desfibriladores')) { add('Sanidad y servicios', 'Desfibriladores externos', 'Equipos', p => p.desfibriladores, 'Registros geolocalizados fuera del ámbito sanitario.'); per10('Sanidad y servicios', 'Desfibriladores externos', 'desfibriladores', popNote) }
  if (cols.has('km_hospital')) add('Sanidad y servicios', 'Distancia al hospital', 'km', p => p.km_hospital, 'MITECO 2023 · distancia al hospital más cercano.')
  if (cols.has('cobertura_100mbps')) add('Sanidad y servicios', 'Cobertura de 100 Mbps', '%', p => p.cobertura_100mbps, popNote)

  if (cols.has('colegios_primaria')) add('Educación', 'Colegios de primaria', 'Centros', p => p.colegios_primaria, popNote)
  if (cols.has('centros')) { add('Educación', 'Centros educativos', 'Centros', p => p.centros, 'Centros en alta geolocalizados.'); per10('Educación', 'Centros educativos', 'centros', popNote) }
  if (cols.has('porc_estudios_superiores')) add('Educación', 'Estudios superiores', '%', p => p.porc_estudios_superiores, popNote)

  if (cols.has('siniestros_con_victimas')) { add('Seguridad vial', 'Siniestros con víctimas 2024', 'Casos', p => p.siniestros_con_victimas, dgt); per10('Seguridad vial', 'Siniestros con víctimas 2024', 'siniestros_con_victimas', dgt) }
  if (cols.has('hospitalizados')) add('Seguridad vial', 'Hospitalizados 2024', 'Personas', p => p.hospitalizados, dgt)
  if (cols.has('fallecidos')) add('Seguridad vial', 'Fallecidos 2024', 'Personas', p => p.fallecidos, dgt)
  if (cols.has('peatones_heridos_graves')) add('Seguridad vial', 'Peatones heridos graves 2024', 'Personas', p => p.peatones_heridos_graves, dgt)
  if (cols.has('bicicletas_heridos_graves')) add('Seguridad vial', 'Ciclistas heridos graves 2024', 'Personas', p => p.bicicletas_heridos_graves, dgt)
  if (cols.has('motocicletas_heridos_graves')) add('Seguridad vial', 'Motoristas heridos graves 2024', 'Personas', p => p.motocicletas_heridos_graves, dgt)

  if (results) {
    add('Elecciones 28M', '28M · Participación', '%', (_, e) => pct(e.emitidos, e.emitidos + e.abstenciones), electionNote)
    add('Elecciones 28M', '28M · Abstención', '%', (_, e) => pct(e.abstenciones, e.emitidos + e.abstenciones), electionNote)
    add('Elecciones 28M', '28M · Votos emitidos', 'Votos', (_, e) => e.emitidos, electionNote)
    add('Elecciones 28M', '28M · Voto blanco / válidos', '%', (_, e) => pct(e.blancos, e.emitidos - e.nulos), electionNote)
    add('Elecciones 28M', '28M · Voto nulo / emitidos', '%', (_, e) => pct(e.nulos, e.emitidos), electionNote)
    add('Elecciones 28M', '28M · Margen de victoria', 'pp', (_, e) => e.comparable && e.ranking.length > 1 ? pct(e.ranking[0][2] - e.ranking[1][2], e.emitidos - e.nulos) : null, electionNote)
    const labels = new Map()
    for (const e of Object.values(results)) for (const [name] of e.partidos) labels.set(name, (labels.get(name) || 0) + 1)
    for (const [name, count] of [...labels].sort((a, b) => b[1] - a[1])) {
      if (count < 5) continue
      add('Elecciones 28M', '28M · ' + name, '%', (_, e) => {
        const party = e.partidos.find(p => p[0] === name)
        return e.comparable && party ? pct(party[2], e.emitidos - e.nulos) : null
      }, '28M · Votos sobre válidos. Solo siglas idénticas. Gris si falta la candidatura o el recuento no es aditivo. Las coaliciones se mantienen separadas.')
    }
    add('Elecciones 28M', '28M · Concejales', 'Ediles', (_, e) => e.partidos.reduce((s, p) => s + p[1], 0), electionNote)
  }
  if (complemento?.filas) {
    const fuente = 'complemento.json'
    const presupuesto = p => complemento.filas[p.codigo]?.[0] ?? null
    const nota = 'Hacienda · CONPREL vía España Viva. Gasto inicial de 2026 del ayuntamiento sin organismos ni empresas dependientes. No es gasto ejecutado. Gris si falta el dato.'
    const grupo = 'Economía y empleo'
    metrics['Presupuesto inicial 2026'] = ['€', presupuesto, nota, grupo, fuente]
    if (cols.has('poblacion')) metrics['Presupuesto inicial 2026 por habitante'] = ['€/hab.', p =>
      presupuesto(p) == null || !(p.poblacion > 0) ? null : presupuesto(p) / p.poblacion,
      nota + ' Dividido por la población INE de 2025.', grupo, fuente]
    metrics['Altitud del núcleo capital'] = ['m', p => complemento.filas[p.codigo]?.[1] ?? null,
      '© IGN vía España Viva. Cota del núcleo capital, no la media del término municipal.', 'Territorio', fuente]
  }
  return metrics
}

function detalleMunicipal(d, p) {
  const line = document.createElement('p')
  const bits = ['INE ' + p.codigo]
  if (p.poblacion != null) bits.push(fmt(p.poblacion) + ' habitantes (2025)')
  if (p.area_km2 != null) bits.push(fmt(p.area_km2) + ' km²')
  line.textContent = bits.join(' · ')
  d.append(line)
  const roadRef = (p.aeropuerto_cercano || '').trim(), hospital = (p.hospital_cercano || '').trim()
  if (roadRef || hospital) {
    const cerca = document.createElement('p')
    if (roadRef) cerca.textContent += 'Vía de referencia · ' + roadRef + ' (' + fmt(p.km_aeropuerto) + ' km)'
    if (hospital) cerca.textContent += (cerca.textContent ? ' · ' : '') + 'Hospital más cercano: ' + hospital + ' (' + fmt(p.km_hospital) + ' km)'
    if (cerca.textContent) d.append(cerca)
  }
  if (!p.e) return
  const e = p.e, src = document.createElement('a')
  src.href = e.url
  src.textContent = '28M · RTVE · ' + fmt(e.emitidos) + ' votos emitidos'
  d.append(src)
  const summary = document.createElement('p')
  summary.textContent = fmt(e.abstenciones) + ' abstenciones · ' + fmt(e.blancos) + ' blancos · ' + fmt(e.nulos) + ' nulos'
  if (!e.comparable) summary.textContent += ' · Recuentos por candidatura no aditivos. Sin margen de victoria.'
  d.append(summary)
  const table = document.createElement('table')
  for (const row of [['Lista', 'Votos', 'Ediles'], ...e.ranking.map(([n, s, v]) => [n, fmt(v), fmt(s)])]) {
    const tr = table.insertRow()
    for (const value of row) tr.insertCell().textContent = value
  }
  d.append(table)
}

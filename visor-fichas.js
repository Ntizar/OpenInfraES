const CAMPOS_OCULTOS = new Set(["slug","claves","geo_fuente","geo_fuente__f","geo_fuente__v","verif",
  "nombre_norm",   // clave interna para buscar y cruzar: no es dato
  "fecha_verificacion","color","color_tec","_objeto","objectid","id","gid","osm_id","fuente","source"]);

const ETIQUETA = {
  // «distancia» en una incidencia de la DGT no es una distancia: es el punto kilométrico
  distancia: "Punto kilométrico", kilometro: "Kilómetro", km: "Kilómetro",
  carril: "Carril afectado", sentido: "Sentido", tipo: "Tipo de incidencia",
  subtipo: "Detalle", estado: "Estado", tipo_sitio: "Ubicación", status: "Estado",
  disponibilidad: "Disponibilidad", categoria: "Categoría", fase: "Fase",
  gravedad: "Gravedad", provincia: "Provincia", municipio: "Municipio",
  capacidad: "Caudal de diseño (m³/día)", qentrada_he: "Habitantes equivalentes",
  anio_poblacion: "Año del padrón", area_km2: "Superficie (km²)",
  codigo_postal: "Código postal",
  cod_ine_municipio: "Código INE del municipio", municipio_ine: "Municipio",
  poblacion_municipio: "Población del municipio", anio_poblacion_municipio: "Año del padrón",
  provincia_municipio: "Provincia del municipio", cod_demar: "Código de demarcación",
  demarcacion_oficial: "Demarcación (nombre oficial)",
  poblacion_fuente: "Fuente de la población", provincia_nombre: "Provincia",
  provincia: "Provincia", provincia_codigo: "Código de provincia",
  paraje: "Paraje", municipio: "Núcleo municipal", exacta: "Exacta", aproximada: "Aproximada",
  geo_precision: "Precisión de la coordenada", indice_impacto_hidrologico: "Índice de impacto",
  desde: "Desde", hasta: "Hasta", carretera: "Carretera",
  name:"Nombre", nombre:"Nombre", nombre_oficial:"Nombre oficial", nom_demar:"Demarcación",
  technology_normalized:"Tecnología", technology_ree:"Tecnología (REE)", installed_capacity_mw:"Potencia (MW)",
  installed_capacity_mw_electra:"Potencia ELECTRA (MW)", owner:"Propietario", province:"Provincia",
  Provincia:"Provincia", municipality:"Municipio", autonomous_region:"Comunidad", status:"Estado",
  cod_ine:"Código INE", nuts:"Código NUTS", poblacion:"Población", superficie_km2:"Superficie (km²)",
  magnitud:"Magnitud", profundidad_km:"Profundidad (km)", lugar:"Lugar", hora:"Hora", region:"Región",
  /* clima: la unidad va EN la etiqueta, que es lo que impide leer "18" y no saber de qué */
  temperatura:"Temperatura (°C)", sensacion:"Sensación (°C)", humedad:"Humedad (%)",
  lluvia_mm:"Lluvia (mm/h)", viento_kmh:"Viento (km/h)", viento_dir:"Dirección del viento (°)",
  rumbo:"Rumbo de la barba (°)", tiempo:"Estado del cielo", modelo:"Modelo", tramo:"Tramo",
  mensaje:"Mensaje del panel", carretera:"Carretera", km:"Kilómetro", nivel:"Nivel",
  potencia_max_kw:"Potencia máx. (kW)", conectores:"Conectores", direccion:"Dirección",
  titular:"Titular", tipo:"Tipo", categoria:"Categoría", uso:"Uso", estado_registro:"Estado",
  // tráfico: la unidad va en la etiqueta, que un 8.683 sin más no dice nada
  ccaa:"Comunidad", anio:"Año del dato", red:"Red", fuente:"Fuente del dato",
  estacion:"Estación de aforo", imd:"IMD · vehículos/día", pesados_pct:"% de pesados",
  densidad:"Densidad (hab/km²)", paro_pct:"Tasa de paro", superficie_km2:"Superficie (km²)",
  pib_eur:"PIB a precios de mercado (€)", pib_pc:"PIB por habitante (€/hab)",
  ipv_var:"Vivienda · variación anual del precio (%)",
  ipc_var:"IPC general · variación anual (%)",
  poblacion:"Población", nuts:"Código NUTS", tecnologia_ree:"Tecnología (REE)",
  // aeródromos (OurAirports) y alertas de desastre (GDACS)
  iata:"Código IATA", icao:"Código OACI", elevacion_m:"Altitud (m)",
  servicio_programado:"Vuelo regular", enlace:"Enlace oficial",
  tipo_evento:"Tipo de evento", nivel:"Nivel de alerta", pais:"País", publicado:"Publicado",
  titulo:"Título",
  // OGC API Features del MITECO (aforos, canales, calidad del aire)
  organismo:"Organismo de cuenca", situacion:"Situación", cota_m:"Cota (m)",
  inicio:"Año de inicio de medidas", transmision:"Transmisión", sensor:"Sensor",
  codigo_saih:"Código SAIH", codigo_europeo:"Código europeo", demarcacion:"Demarcación",
  codigo:"Código", toma:"Toma", codigo_canal:"Código de canal",
  // masas de agua subterránea (PHC 2022-2027) y deslinde de costas
  estado_global:"Estado global", estado_cuantitativo:"Estado cuantitativo",
  estado_quimico:"Estado químico", riesgo_cuantitativo:"Riesgo cuantitativo",
  riesgo_quimico:"Riesgo químico", periodo:"Periodo evaluado",
  tipo_linea:"Tipo de línea", referencia:"Referencia del deslinde"
};

function nombreCampo(k, c) {
  // Lo que declara la capa gana al diccionario global: `etiquetas` llevaba 100 capas escrito
  // para nada, y es donde una capa sabe que su `km` es un punto kilometrico y no una distancia.
  if (c && c.etiquetas && c.etiquetas[k] && c.etiquetas[k] !== k) return c.etiquetas[k];
  if (Object.hasOwn(lecturaMapa.nombres,k)) return lecturaMapa.nombres[k];
  return ETIQUETA[k] || k.replace(/_/g, " ").replace(/\b\w/g, m => m.toUpperCase());
}

/* Códigos de estado del registro: al usuario le dicen algo, al leerlos crudos no.
   Se traducen aquí y no en el capturador, para que valga en todas las capas. */
/* Códigos → castellano. Salen del barrido de las 47 capas del visor: son los valores que
   realmente aparecen en los GeoJSON, no una lista de la documentación.
   Los de la DGT son DATEX II (norma europea); traducirlos es lo que convierte un pinchar en
   «subtipo: slipperyRoad» en «Firme deslizante». */
const VALORES = {
  // Zonas de bajas emisiones (NAP de Tráfico, DATEX 1.0): el tipo de acceso que declara la
  // zona, y los valores crudos de `noEntry` que aparecen en 59 de las 59 zonas.
  noEntry: "entrada prohibida", noEntryExceptAccess: "entrada prohibida salvo acceso",
  accessRestricted: "acceso restringido", noEntryCertainVehicles: "entrada prohibida a ciertos vehículos",
  noEntryAllVehicles: "entrada prohibida a todos", noEntryCertainVehiclesCertainTime: "entrada prohibida a ciertos vehículos en CertainTime",
  noEntryAllVehiclesCertainTime: "entrada prohibida a todos en CertainTime",
  noEntryCertainVehiclesCertainTimeCertainType: "entrada prohibida a ciertos vehículos en CertainTimeCertainType",
  noEntryAllVehiclesCertainTimeCertainType: "entrada prohibida a todos en CertainTimeCertainType",
  noEntryExceptBuses: "entrada prohibida salvo autobuses", noEntryExceptResidents: "entrada prohibida salvo residentes",
  accessRestrictionType: "restricción de acceso",
  inOperation: "en funcionamiento", notInOperation: "no en funcionamiento",
  planned: "prevista", underStudy: "en estudio", approved: "aprobada", published: "publicada",
  // informes de accidentes ferroviarios (CIAF/ERA): método de geolocalización y tipo de suceso
  via_pk: "Punto kilométrico real sobre la vía", via_pkteorico: "Punto kilométrico teórico de la línea",
  estacion_ign: "Estación (nomenclátor del IGN)", estacion_adif: "Estación (Adif)",
  poblacion: "Población del informe", sin_geo: "Sin coordenadas",
  no_aplica: "No aplica",
  arrollamiento: "Arrollamiento", descarrilamiento: "Descarrilamiento", colision: "Colisión",
  fallos_senal: "Fallo de señalización", paso_a_nivel: "Paso a nivel", incendio: "Incendio",
  // tipos de vía de OSM que llegan en los carriles bici
  living_street: "Calle residencial", motorway_link: "Enlace de autopista",
  trunk_link: "Enlace de autovía", primary_link: "Enlace de vía primaria",
  secondary_link: "Enlace de vía secundaria", tertiary_link: "Enlace de vía terciaria",
  // estado de registro / fase
  en_operacion: "En operación", en_construccion: "En construcción", en_servicio: "En servicio",
  desmantelamiento: "En desmantelamiento", autorizada: "Autorizada", autorizado: "Autorizado",
  vigente: "Vigente", historico: "Histórico", produccion: "En producción", parado: "Parado",
  clausurada: "Clausurada", clausurado: "Clausurado", paralizada: "Paralizada",
  fuera_de_servicio: "Fuera de servicio", active: "Activa", inactive: "Inactiva",
  // gravedad de la incidencia (DATEX)
  highest: "Máxima", high: "Alta", medium: "Media", low: "Baja",
  // categoría de instalación
  parque_eolico: "Parque eólico", fotovoltaica: "Planta fotovoltaica", termosolar: "Planta termosolar",
  aeroportuaria: "Instalación aeroportuaria", terminal: "Terminal",
  almacen_temporal_individualizado: "Almacenamiento temporal individualizado",
  interes_general_estado: "Interés general del Estado", estacion_compresion: "Estación de compresión",
  logistica_gnl: "Logística de GNL", desaladora: "Desaladora", embalse: "Embalse",
  // MITECO · estado de masas de agua (2027): tipo de zona y subunidad
  waterBody: "Masa de agua", coastalWaterBody: "Masa de agua costera",
  groundWaterBody: "Masa de agua subterránea", lakeWaterBody: "Masa de agua lacustre",
  transitionalWaterBody: "Masa de agua de transición",
  euSubUnitCode: "Código de subunidad UE",
  // PHES: el atlas y la protección se leen en el mapa, no como códigos crudos
  greenfield: "Greenfield · sin embalse", bluefield: "Bluefield · embalse existente",
  brownfield: "Brownfield · minería", ocean: "Ocean · agua de mar",
  turkey: "Turkey's Nest · ladera",
  LIC: "LIC · Natura 2000", ZEPA: "ZEPA · aves", Geoparque: "Geoparque UNESCO",
  "Parque natural": "Parque natural", "Monumento natural": "Monumento natural",
  // carburantes
  arrendada: "Arrendada", uso_propio: "Uso propio", reserva_estrategica: "Reserva estratégica",
  sin_actividad: "Sin actividad", sin_consignaciones: "Sin consignaciones",
  sin_contratos: "Sin contratos", materias_primas: "Materias primas",
  // DGT · DATEX II · tipo de incidencia
  roadOrCarriagewayOrLaneManagement: "Gestión de la vía",
  abnormalTraffic: "Tráfico anómalo",
  speedManagement: "Gestión de velocidad",
  nonWeatherRelatedRoadCondition: "Estado de la vía",
  poorEnvironment: "Condiciones ambientales adversas",
  generalInstructionToRoadUsers: "Indicación a los conductores",
  vehicleObstruction: "Vehículo obstruyendo", obstruction: "Obstrucción",
  camera: "Cámara", otra: "Otra",
  // DATEX · detalle
  laneClosures: "Corte de carriles", carriagewayClosures: "Corte de calzada",
  vehicleStorageInOperation: "Estacionamiento de vehículos",
  singleAlternateLineTraffic: "Paso alternativo", slowTraffic: "Tráfico lento",
  narrowLanes: "Carriles estrechos", obstructionOnTheRoad: "Obstrucción en la calzada",
  lanesDeviated: "Carriles desviados", speedRestrictionInOperation: "Limitación de velocidad",
  roadClosed: "Carretera cortada", roadSurfaceInPoorCondition: "Firme en mal estado",
  slipperyRoad: "Firme deslizante", badWeather: "Mal tiempo",
  visibilityReduced: "Visibilidad reducida", driveCarefully: "Conduzca con precaución",
  incident: "Incidente", newRoadworksLayout: "Obras · nuevo trazado",
  intermittentShortTermClosures: "Cortes intermitentes",
  doNotUseSpecifiedLanesOrCarriageways: "No usar los carriles indicados",
  useOfSpecifiedLanesOrCarriagewaysAllowed: "Uso permitido de los carriles indicados",
  vehicleWithOverwideLoad: "Vehículo con carga sobredimensionada",
  weightRestrictionInOperation: "Limitación de peso",
  peopleOnRoadway: "Personas en la calzada",
  cyclistsOnRoadway: "Ciclistas en la calzada",
  // DATEX · tráfico anómalo (la DGT añade códigos nuevos sin avisar: si aparece uno sin traducir,
  // el validador lo canta y el refresco NO se congela — el gate estricto es validar.yml)
  heavyTraffic: "Tráfico denso", queue: "Cola", stationaryTraffic: "Retención",
  slowVehicle: "Vehículo lento", keepToTheLeft: "Obligación de circular por la izquierda",
  longTermRoadworks: "Obras de larga duración",
  // DATEX · carril
  allLanesCompleteCarriageway: "Calzada completa", rightLane: "Carril derecho",
  leftLane: "Carril izquierdo", middleLane: "Carril central", tidalFlowLane: "Carril reversible",
  carPoolLane: "Carril VAO", busLane: "Carril bus", centralReservation: "Mediana",
  turningLane: "Carril de giro",
  // DATEX: carril reservado a vehículos lentos (el camión que sube un puerto a 40 km/h).
  crawlerLane: "Carril de vehículos lentos",
  // DATEX · sentido
  unspecifiedCarriageway: "No especificado", exitSlipRoad: "Salida", entrySlipRoad: "Incorporación",
  serviceRoad: "Vía de servicio", both: "Ambos sentidos",
  // códigos DATEX de carril que llegan sin traducir desde las incidencias de la DGT
  escapeLane: "Carril de escape", setDownArea: "Zona de parada",
  noOvertaking: "Prohibido adelantar",
  positive: "Sentido creciente", negative: "Sentido decreciente",
  // tecnología normalizada (plantas.geojson) y estado del registro OSM
  solar_pv: "Solar fotovoltaica", solar_thermal: "Solar térmica", wind: "Eólica",
  hydro: "Hidráulica", pumped_hydro: "Hidro bombeo", ccgt: "Ciclo combinado",
  coal: "Carbón", nuclear: "Nuclear", other: "Otras", fuel_gas: "Fuel/gas",
  in_service: "En servicio",
  // categorías de CORES
  almacen_definitivo: "Almacenamiento definitivo", fabrica_combustible: "Fábrica de combustible",
  almacen_temporal_centralizado: "Almacenamiento temporal centralizado",
  // ubicación del panel de mensaje variable
  openSpace: "Aire libre", inBuilding: "En edificio",
  // valores de las zonas protegidas y de la evolución de masas (OGC API MITECO)
  euProtectedAreaCode: "Código de área protegida UE",
  designatedWaters: "Aguas designadas",
  shellfishDesignatedWater: "Aguas designadas para moluscos",
  changeBothAggregationAndSplitting: "Cambio de agregación y segregación",
  changeCode: "Cambio de código",
  changeExtendedArea: "Ampliación de área",
  changeReducedArea: "Reducción de área",
  euGroundWaterBodyCode: "Código de masa de agua subterránea UE",
  notRegulated: "No regulado",
  // códigos de variables observadas de AEMET
  eEmtMp: "Código AEMET eEmtMp",
  eImtMp: "Código AEMET eImtMp",
  eVmtMp: "Código AEMET eVmtMp",
  emtMp: "Código AEMET emtMp",
  mMp: "Código AEMET mMp",
  mtMp: "Código AEMET mtMp",
  sMp: "Código AEMET sMp",
  semtMp: "Código AEMET semtMp",
  smtMp: "Código AEMET smtMp",
  // valores de las zonas protegidas y de la evolución de masas
  noChange: "Sin cambio",
  bathingWaters: "Aguas de baño",
  coastalBathingWater: "Aguas de baño costeras",
  lakeBathingWater: "Aguas de baño de lago",
  riverBathingWater: "Aguas de baño de río",
  transitionalBathingWater: "Aguas de baño de transición",
  euSurfaceWaterBodyCode: "Código de masa de agua superficial UE",
  drinkingWaterProtectionArea: "Zona de protección de agua potable",
  // categorías del registro REE (visibles en las capas de VISOR-002)
  solar_fv: "Solar fotovoltaica", flujo_invertido: "Flujo invertido (bombeo)",
};

function valorLegible(v, campo) {
  // Un código NO es una cifra: "05184" no se convierte en "5.184" ni pierde el cero.
  if (campo && /^(cod|codigo|id|slug)/i.test(String(campo)) && v !== null && v !== undefined && v !== "") {
    return String(v);
  }
  // los arrays de datos (titulares de una nuclear, por ejemplo) se leen en una línea
  if (Array.isArray(v)) {
    const t = v.filter(x => x !== null && x !== undefined && typeof x !== "object")
               .map(x => String(x).trim()).filter(Boolean).join(" · ");
    return t || null;
  }
  if (v === null || v === undefined || v === "") return null;
  // objetos y arrays no son datos legibles: "[object Object]" no le dice nada a nadie
  if (typeof v === "object") return null;
  if (typeof v === "string") {
    const crudo = v.trim();
    // primero tal cual (los códigos DATEX son camelCase) y solo después en minúsculas
    if (VALORES[crudo]) return VALORES[crudo];
    const bajo = crudo.toLowerCase();
    if (VALORES[bajo]) return VALORES[bajo];
    // fechas ISO → dd/mm/aaaa hh:mm, que es como se leen aquí
    if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(crudo)) {
      return crudo.slice(0, 16).replace("T", " ")
        .replace(/^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})$/, "$3/$2/$1 $4:$5");
    }
  }
  if (typeof v === "boolean") return v ? "sí" : "no";
  if (typeof v === "number") return v.toLocaleString("es-ES", { maximumFractionDigits: 2 });
  const t = String(v).trim();
  if (t === "" || t === "[object Object]" || t === "undefined" || t === "null" || t === "NaN") return null;
  const n = Number(t);
  if (!isNaN(n) && /^-?[0-9.,]+$/.test(t)) return n.toLocaleString("es-ES", { maximumFractionDigits: 2 });
  return t.slice(0, 160);
}

const TECNOLOGIA_ES = {
  solar_pv: "Solar fotovoltaica", solar_thermal: "Solar térmica", wind: "Eólica",
  hydro: "Hidráulica", pumped_hydro: "Hidro bombeo", ccgt: "Ciclo combinado",
  nuclear: "Nuclear", coal: "Carbón", cogeneration: "Cogeneración",
  fuel_gas: "Fuel/gas", other: "Otras", biomass: "Biomasa", waste: "Residuos",
  eolica: "Eólica", solar: "Solar", hidraulica: "Hidráulica", gas: "Gas",
  solar_fv: "Solar fotovoltaica", flujo_invertido: "Flujo invertido (bombeo)"
};
function nombreTecnologia(v) { return TECNOLOGIA_ES[String(v||"").toLowerCase()] || v; }

/* Un valor que es un color (#rrggbb) no es una etiqueta: en la leyenda no dice nada. */
function esColor(v) {
  return typeof v === "string" && /^#[0-9a-fA-F]{3,8}$/.test(v.trim());
}

/* ---------- ficha: métricas destacadas y qué hay al lado ----------
   El mapa es un índice de datos: al pinchar algo no basta con repetir sus atributos. Hay que dar
   los números que importan en grande, de dónde salen y qué más hay cerca, pinchable. */
const METRICAS = [
  ["potencia_mw", "Potencia", "MW"], ["installed_capacity_mw", "Potencia", "MW"],
  ["capacidad_hm3", "Capacidad", "hm³"], ["agua_actual_hm3", "Agua embalsada", "hm³"],
  ["capacidad_hm3_anio", "Capacidad", "hm³/año"], ["potencia_max_kw", "Potencia", "kW"],
  ["gasoleo_a", "Gasóleo A", "€/l"], ["magnitud", "Magnitud", "M"], ["km", "Distancia", "km"],
  ["poblacion_municipio", "Población del municipio", "hab"],
  ["temperatura", "Temperatura", "°C"], ["viento_kmh", "Viento", "km/h"],
  ["humedad", "Humedad", "%"],
];
const numES = v => (typeof v === "number"
  ? v.toLocaleString("es-ES", { maximumFractionDigits: Math.abs(v) >= 100 ? 0 : 2 })
  : String(v));

const _RAD = Math.PI / 180;
function distKm(la1, lo1, la2, lo2) {
  const dLa = (la2 - la1) * _RAD, dLo = (lo2 - lo1) * _RAD;
  const a = Math.sin(dLa / 2) ** 2 +
            Math.cos(la1 * _RAD) * Math.cos(la2 * _RAD) * Math.sin(dLo / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(a));
}
/* primer punto de una geometría: para "qué hay cerca" basta, y se declara Aproximado */
function puntaDe(f) {
  const g = (f && f.geometry) || {};
  if (g.type === "Point") return g.coordinates;
  if (g.type === "MultiPoint" || g.type === "LineString") return g.coordinates[0];
  if (g.type === "MultiLineString" || g.type === "Polygon") return g.coordinates[0][0];
  if (g.type === "MultiPolygon") return g.coordinates[0][0][0];
  return null;
}
function nombreDe(p, c) {
  return p.nombre || p.name || p.Nombre || p.nom_demar || p.titulo || p.Rotulo ||
         (c && c.popupTitulo ? p[c.popupTitulo] : null) || null;
}
/* lo más cercano de cada OTRA capa ya cargada: el mapa como índice de datos */
function cercanosA(c, lat, lon, km) {
  const out = [];
  CAPAS.forEach(o => {
    if (o.id === c.id) return;
    const feats = datos[o.id];
    if (!feats || !feats.length) return;
    let mejor = -1, mejorD = Infinity;
    feats.forEach((f, i) => {
      const pt = puntaDe(f);
      if (!pt) return;
      const d = distKm(lat, lon, pt[1], pt[0]);
      if (d < mejorD) { mejorD = d; mejor = i; }
    });
    if (mejor >= 0 && mejorD <= km) {
      const props = feats[mejor].properties || {};
      out.push({ capa: o.id, grupo: o.grupo, etiqueta: nombreDe(props, o) || o.label,
                 rotulo: o.label, i: mejor, d: mejorD });
    }
  });
  return out.sort((a, b) => a.d - b.d).slice(0, 5);
}

/* En la derecha vive UN cuadro a la vez: al abrir uno se cierra el otro, y la leyenda
   (que es automática) deja el sitio y vuelve cuando no hay panel. */
function cerrarPanelesDerecha(excepto) {
  if (excepto !== "info") {
    INFO_CAPA=null;
    const i = document.getElementById("info-der");
    if (i) i.classList.remove("on");
  }
  if (excepto !== "dato") {
    const pd = document.getElementById("panel-dato");
    if (pd) pd.hidden = true;
  }
  if (excepto !== "leyenda") {
    const l = document.getElementById("leyenda");
    if (l) l.hidden = true;
  }
}

/* Resumen en una línea: qué pasa, dónde y desde cuándo. Es lo primero que se lee de un dato
   crudo, y es el hueco donde entrará el resumen de la API de IA cuando esté: misma firma
   (propiedades, capa) → texto, así que no habrá que tocar el panel. */
function resumenDe(p, c) {
  const que = VALORES[p.subtipo] || VALORES[p.tipo];
  if (!que) return null;
  const via = p.carretera || p.Carretera || p.Rotulo || null;
  const km = p.kilometro != null ? p.kilometro : (p.km != null ? p.km : p.distancia);
  const sitio = [p.municipio, p.provincia].filter(Boolean).join(", ");
  const donde = [];
  if (via) donde.push(via + (km != null && km !== "" ? ", km " + km : ""));
  if (sitio && sitio !== via) donde.push(sitio);
  let t = que + (donde.length ? " · " + donde.join(" · ") : "");
  if (p.estado === "active") t += " · activa";
  if (p.desde) t += " · desde " + (valorLegible(p.desde) || String(p.desde).slice(0, 16));
  return t;
}

/* ---------------- INE · renta del municipio ----------------
   `datos/ine/municipios.json` (scripts/ine_municipios.py) trae la renta media y mediana de cada
   municipio, cruzada por el código INE de 5 dígitos. Se pide UNA vez, bajo demanda, y se queda en
   memoria: 150 KB no justifican meterla en el arranque. El fichero es también lo que consulta un
   MCP, así que la clave es el código y no el nombre. */
const INE_MUN = { datos: null, pidiendo: false, esperando: [] };
function pedirIneMunicipio(alLlegar) {
  if (alLlegar) INE_MUN.esperando.push(alLlegar);
  if (INE_MUN.datos) { INE_MUN.esperando.splice(0).forEach(f => f()); return; }
  if (INE_MUN.pidiendo) return;
  INE_MUN.pidiendo = true;
  fetch("datos/ine/municipios.json?v=" + VER_DATOS)
    .then(r => r.ok ? r.json() : null)
    .then(d => {
      INE_MUN.datos = d;
      INE_MUN.esperando.splice(0).forEach(f => f());
    })
    .catch(() => { INE_MUN.esperando.splice(0).forEach(f => f()); })
    .finally(() => { INE_MUN.pidiendo = false; });
}
function codMunicipio(p) {
  const cod = String((p && (p.cod_ine_municipio || p.cod_ine)) || "").replace(/\D/g, "").padStart(5, "0");
  // Un código de provincia como 07 no identifica al municipio 00007.
  return /^(0[1-9]|[1-4]\d|5[0-2])(?!000)\d{3}$/.test(cod) ? cod : null;
}
/* Bloque para la ficha. Vale para cualquier capa que traiga `cod_ine_municipio`: la ficha de una
   planta dice también cómo es el municipio donde está. */
function bloqueIne(p) {
  const cod = codMunicipio(p);
  if (!cod || !INE_MUN.datos || !INE_MUN.datos.municipios) return "";
  const m = INE_MUN.datos.municipios[cod];
  if (!m) return "";
  const ind = INE_MUN.datos.indicadores || {};
  let lineas = Object.keys(ind).filter(k => m[k] != null)
    .map(k => `<div class="pd-k"><span>${esc(ind[k].etiqueta)}</span><span>${esc(numES(m[k]) + " " + (ind[k].unidad || ""))}</span></div>`)
    .join("");
  // Densidad: sale de la población y la superficie que ya trae el propio polígono, sin otra fuente.
  const hab = Number(p.poblacion), km2 = Number(p.area_km2);
  if (hab > 0 && km2 > 0)
    lineas += `<div class="pd-k"><span>Densidad</span><span>${nf(hab / km2)} hab/km²</span></div>`;
  if (!lineas) return "";
  const urlIne = urlSegura(INE_MUN.datos.url) || "https://www.ine.es/experimental/atlas/experimental_atlas.htm";
  return `<div class="pd-sec">INE · renta del municipio ${esc(INE_MUN.datos.anyo || "")}</div>` +
    `<div class="pd-grid">${lineas}</div>` +
    `<div class="pd-nota">Municipio INE ${esc(cod)} · Atlas de distribución de renta de los hogares · ` +
    `<a href="${urlIne}" ` +
    `target="_blank" rel="noopener">ver en el INE ↗</a></div>`;
}

let cargaLocal;
function datosLocales(){
  return cargaLocal ||= panelesVisor.json("datos/consumos_locales.json?v="+VER_DATOS)
    .catch(()=>{cargaLocal=null;return null});
}
async function indicadoresLocales(cod, nodo){
  const d=await datosLocales(), m=d?.municipios[cod];
  if(!m || !nodo.isConnected) return;
  const n=x=>x.toLocaleString("es-ES",{maximumFractionDigits:2});
  const link=(url,label)=>`<a style="color:var(--acento,#22d3ee)" href="${esc(url)}" target="_blank" rel="noopener">${label} ↗</a>`;
  let html=`<div class="pd-sec">Municipio · ${esc(m[0])} · ${esc(cod)}</div>
    <div>${n(m[2])} habitantes · ${m[3]} · ${link("https://www.ine.es/jaxiT3/Tabla.htm?t=29005","INE")}</div>`;
  for(const [k,label,u,total] of [["agua","Agua facturada","m³","m³"],["luz","Electricidad facturada","kWh","MWh"]]){
    const v=d.consumos[cod]?.[k];
    if(!v) continue;
    const [year,pc,sum,prev]=v;
    const estadoLocal = d.estado_fuentes?.[k];
    const notaLocal = estadoLocal ? [estadoLocal.estado,estadoLocal.motivo,estadoLocal.comprobado].filter(Boolean).join(" · ") : "Actualización sin verificar";
    html+=`<div style="margin-top:10px">${label} · ${year}<br><strong>${n(pc)} ${u}/hab.</strong>
    ${prev ? ' · '+(pc>prev?'+':'')+n((pc/prev-1)*100)+' % frente a '+(year-1):''}
    <div class="pd-nota">${n(sum)} ${total} en total · ${link(d.fuentes[k],k==="agua"?"Canal de Isabel II · CM":"Comunidad de Madrid")}<br>${esc(notaLocal)}</div></div>`;
  }
  if(d.consumos[cod]) html+='<div class="pd-nota">Facturación anual de todos los usos por residente. La cobertura del Canal puede ser parcial.</div>';
  nodo.innerHTML=html;
}

let referenciasGIS;
async function fichaTerritorial(cod, nodo) {
  if (!nodo || !/^\d{5}$/.test(cod)) return;
  const cargar = async nombre => {
    const res = await fetch("datos/" + nombre + "?v=" + VER_DATOS);
    if (!res.ok) throw Error(nombre);
    return res.json();
  };
  try {
    referenciasGIS ??= Promise.all(["gis-codigos.json","gis-provincia.geojson","gis-ccaa.geojson","gis-series.json"].map(cargar));
    const [claves, provincias, autonomias, precios] = await referenciasGIS;
    if (!nodo.isConnected || !claves[cod]) return;
    const [nuts2,nuts3,ca,pr,pob] = claves[cod];
    const zona = (geo, id) => geo.features.find(f=>f.properties.codigo===id)?.properties;
    const prov = zona(provincias,pr), region = zona(autonomias,ca);
    if (!prov || !region) return;
    const tasa = r => r.farmacias_10000.toLocaleString("es-ES",{minimumFractionDigits:2});
    nodo.innerHTML = '<div class="pd-sec">Territorio · INE '+esc(cod)+'</div>' +
      '<div class="pd-k"><span>Provincia · '+esc(nuts3)+'</span><span>'+esc(prov.nombre)+'</span></div>' +
      '<div class="pd-k"><span>Comunidad · '+esc(nuts2)+'</span><span>'+esc(region.nombre)+'</span></div>' +
      (pob ? '<div class="pd-k"><span>Población municipal 2014</span><span>'+nf(pob)+'</span></div>' : '') +
      '<div class="pd-nota">Farmacias por 10.000 hab. en 2023 · Provincia '+tasa(prov)+' · Comunidad '+tasa(region)+
      ' · <a target="_blank" rel="noopener" href="https://gis.miteco.gob.es/geoserver/retodemografico/ows?service=WFS&version=2.0.0&request=GetCapabilities">MITECO ↗</a></div>';
    if (pr !== "28") return;
    nodo.insertAdjacentHTML("beforeend", '<div class="pd-sec">Tasación de vivienda libre · €/m²</div>' +
      '<select aria-label="Trimestre de tasación" style="background:var(--panel-solido);color:var(--tinta);border:1px solid var(--borde);padding:5px"></select><div data-precios></div>' +
      '<div class="pd-nota"><a target="_blank" rel="noopener" href="https://datos.comunidad.madrid/dataset/valor_tasado_vivienda_municipio_antiguedad">Municipios ↗</a> · <a target="_blank" rel="noopener" href="https://datos.comunidad.madrid/dataset/valor_tasado_vivienda_tipo">Comunidad y España ↗</a></div>');
    const sel = nodo.querySelector("select");
    for (const t of Object.keys(precios).sort().reverse()) sel.add(new Option(t,t));
    sel.onchange = () => {
      const datos = precios[sel.value];
      nodo.querySelector("[data-precios]").innerHTML = [[cod,"Municipio"],[ca,"Comunidad"],["ES","España"]].map(([id,titulo])=>{
        const v=datos[id]?.eur_m2;
        return '<div class="pd-k"><span>'+titulo+'</span><span>'+(Number.isFinite(v)?v.toLocaleString("es-ES",{minimumFractionDigits:1,useGrouping:"always"}):"Sin dato")+'</span></div>';
      }).join("");
    };
    sel.onchange();
  } catch (e) {
    referenciasGIS = null;
    nodo.textContent = "Comparación territorial no disponible.";
  }
}

/* Ficha ampliada de una instalación (PISERVI): el JSON de la capa (`c.fichas`) trae secciones,
   etiquetas, tablas y una ficha por id. La imagen del esquema no está en el repo: la sirve el
   proxy /api/piservi/esquema/{id} de la app de NaN; en la copia estática de Pages no existe y
   se dice, sin dejar la imagen rota. */
const FICHAS_AMP = {};
const FICHA_SIN_IMG = "Imagen no disponible en esta copia: el esquema de vías y la foto aérea se sirven solo desde la app de NaN (openinfraes-ntizar-ntizar.apps.nan.builders) para no copiar 1.400 imágenes de Adif.";
function fichaAmpliadaHtml(D, f, nombre) {
  const et = D.etiquetas || {}, c = f.c || {}, t = f.t || {};
  const sub = s => String(s).replace(/\{a1\}/g, c.a1 || "").replace(/\{a2\}/g, c.a2 || "");
  const celda = v => {
    if (v === null || v === undefined || v === "") return "—";
    const s = String(v);
    return /^https?:\/\//i.test(s) && urlSegura(s)
      ? `<a href="${urlSegura(s)}" target="_blank" rel="noopener noreferrer">ver ↗</a>`
      : esc(s);
  };
  let html = f.f ? `<div class="pd-nota">Ficha PISERVI: ${esc(f.f)}</div>` : "";
  for (const s of D.secciones || []) {
    let bloque = "";
    for (const k of s.campos || []) {
      if (c[k] === undefined || c[k] === null || c[k] === "") continue;
      bloque += `<div class="pd-k"><span>${esc(et[k] || k)}</span><span>${celda(c[k])}</span></div>`;
    }
    for (const tid of s.tablas || []) {
      const filas = t[tid], def = (D.tablas || {})[tid];
      if (!filas || !filas.length || !def) continue;
      const cols = def.columnas || [];
      bloque += `<div class="pd-sec">${esc(def.titulo || tid)} · ${filas.length}</div>` +
        `<div class="pd-tabla"><table><tr>${cols.map(x => `<th>${esc(sub(x[1]))}</th>`).join("")}</tr>` +
        filas.map(r => `<tr>${cols.map((_, i) => `<td>${celda(r[i])}</td>`).join("")}</tr>`).join("") +
        `</table></div>`;
    }
    if (s.imagen) {
      // sin loading="lazy" a propósito: en Pages (sin proxy) el hueco se queda vacío y sin aviso;
      // pidiéndola al abrir el desplegable, falla pronto y pintaImagenesFicha() lo explica.
      const alt = nombre ? " · " + String(nombre) : "";
      if (f.esq) bloque += `<div class="pd-sec">Esquema de vías</div>` +
        `<img class="pd-esquema" alt="Esquema de vías${esc(alt)}" src="/api/piservi/esquema/${esc(f.esq)}">`;
      if (f.foto) bloque += `<details data-ficha2><summary>Foto aérea</summary>` +
        `<img class="pd-esquema" alt="Foto aérea${esc(alt)}" src="/api/piservi/esquema/${esc(f.foto)}"></details>`;
    }
    if (bloque) html += `<div class="pd-sec">${esc(s.titulo)}</div>${bloque}`;
  }
  return html;
}
function pintaImagenesFicha(caja) {
  for (const img of caja.querySelectorAll("img.pd-esquema")) {
    const fallo = () => {
      const aviso = document.createElement("div");
      aviso.className = "pd-nota";
      aviso.textContent = FICHA_SIN_IMG;
      img.replaceWith(aviso);
    };
    img.addEventListener("error", fallo);
    if (img.complete && img.naturalWidth === 0) fallo();
  }
}
function abrirPanelDato(p, c, latlng) {
  cerrarPanelesDerecha("dato");
  const panel = document.getElementById("panel-dato");
  const cuerpo = document.getElementById("panel-dato-cuerpo");
  if (!panel || !cuerpo) return;
  panel.dataset.origen=c.id;
  delete panel.dataset.punto;   // una ficha normal sustituye al dossier de punto
  quitaMarcaPunto();

  // en una incidencia no hay nombre: el título útil es la vía y su punto kilométrico
  const viaTit = p.carretera
    ? p.carretera + ((p.km ?? p.kilometro ?? p.distancia) != null ? " · km " + (p.km ?? p.kilometro ?? p.distancia) : "")
    : null;
  const titulo = (String(p[c.popupTitulo]??"").trim() || null) || p.nombre || p.name || p.nombre_oficial || p.nom_demar || viaTit || p.puerto || p.municipio ||
                 (p.mensaje ? p.mensaje + (p.carretera ? " — " + p.carretera : "") : null) ||
                 p.lugar || etiquetaCorta(p,c);

  // atributos: los declarados por la capa primero, luego el resto.
  // `campos` llega del catálogo de DOS formas: lista de campos (las capas nuevas) u objeto
  // campo→campo (las 132 antiguas, escritas por el generador). Con objeto, `.concat` revienta
  // y la ficha se quedaba vacía — se pinchaba un punto y no pasaba nada. Se normaliza aquí.
  const declarados = Array.isArray(c.campos) ? c.campos : Object.keys(c.campos || {});
  const preferidos = declarados.concat(Object.keys(ETIQUETA));
  const claves = [];
  for (const k of preferidos) {
    if (!(k in p) || CAMPOS_OCULTOS.has(k) || claves.includes(k)) continue;
    if (p[k] !== null && typeof p[k] === "object") continue;
    if (k.indexOf("color") === 0 || k.indexOf("tramo_") === 0) continue;
    claves.push(k);
  }
  for (const k of Object.keys(p)) {

    if (CAMPOS_OCULTOS.has(k) || claves.includes(k)) continue;
    if (k.indexOf("color") === 0 || k.indexOf("tramo_") === 0) continue;
    if (k.endsWith("__f") || k.endsWith("__v")) continue;
    claves.push(k);
  }

  let filas = "", yaVisto = {};
  for (const k of claves) {
    const v = valorLegible(p[k], k);
    if (v === null) continue;
    const firma = nombreCampo(k, c) + "=" + v;     // «Kilómetro 45» dos veces no informa de nada
    if (yaVisto[firma]) continue;
    yaVisto[firma] = 1;
    filas += `<div class="pd-k"><span>${esc(nombreCampo(k, c))}</span><span>${esc(v)}</span></div>`;
  }

  if(!filas && latlng){
    const lat=latlng.lat??latlng[0],lon=latlng.lng??latlng[1];
    filas='<div class="pd-k"><span>Posición consultada</span><span>'+esc(Number(lat).toFixed(5)+", "+Number(lon).toFixed(5))+
      '</span></div><div class="pd-k"><span>Ficha de origen</span><span>Sin descripción individual</span></div>';
  }
  // métricas destacadas: los números que importan, en grande y con su unidad
  let hl = "", nhl = 0;
  for (const [k, etq, uni] of METRICAS) {
    const v = p[k];
    if (nhl >= 3 || v === null || v === undefined || v === "" || isNaN(Number(v))) continue;
    hl += `<div><b>${numES(Number(v))}</b><span>${etq} · ${uni}</span></div>`;
    nhl++;
  }
  const lat = latlng ? (latlng.lat !== undefined ? latlng.lat : latlng[0]) : null;
  const lon = latlng ? (latlng.lng !== undefined ? latlng.lng : latlng[1]) : null;
  const cerca = (lat !== null && isFinite(lat) && isFinite(lon)) ? cercanosA(c, lat, lon, 30) : [];

  // fuente oficial de la capa
  const f = c.fuenteAtlas || FUENTES?.capas?.[c.fuenteBase || c.id];
  let pie = c.provinciaLocal && c.fuenteAtlas ? "" : `<a href="estado.html?capa=${encodeURIComponent(c.id)}" target="_blank" rel="noopener">Fuente y estado del dato ↗</a>`;
  if (c.id === "corredores-bus") {
    const boe = (ref, texto) => `<a href="https://www.boe.es/buscar/doc.php?id=BOE-B-${ref}" target="_blank" rel="noopener">${texto} ↗</a>`;
    if (p.anexo === "C01") {
      pie += boe("2025-19523", "Anteproyecto de 2025 · corredor 8");
      pie += boe("2012-28165", "Antecedente de 2012 · formalización VAC-220");
    } else if (p.anexo === "C02") {
      pie += boe("2025-13226", "Anteproyecto Madrid–Valencia de 2025 · corredor 12");
    }
  }
  if (f) {
    const urlF = urlSegura(f.url);
    const enlace = urlF
      ? `<a href="${urlF}" target="_blank" rel="noopener">${esc(f.fuente)} ↗</a>`
      : `<span class="pd-fuente">${esc(f.fuente)}</span>`;
    pie += `<span>${enlace}</span>`;
    if (f.licencia) pie += `<span class="pd-fuente">${esc(String(f.licencia).slice(0, 46))}</span>`;
    // De dónde salió el dato: API, PDF, otro mapa, fichero u OSM. Va en la ficha, no enterrado.
    if (f.origen_txt) pie += `<span class="pd-fuente">origen: ${esc(f.origen_txt)}` +
      (f.origen_detalle ? ` · ${esc(f.origen_detalle)}` : "") + `</span>`;
    if (f.fecha_dato || f.actualizado) pie += `<span class="pd-fuente">Referencia · ${esc(f.fecha_dato || f.actualizado)}</span>`;
    if (f.descargado) pie += `<span class="pd-fuente">Descarga · ${esc(f.descargado)}</span>`;
  }
  if (p.cod_ine_municipio) {
    // el municipio no se hereda "a ojo": se encaja por geometría contra el polígono oficial
    pie += `<span class="pd-fuente">municipio: INE ${esc(p.cod_ine_municipio)}` +
           (p.anio_poblacion_municipio ? ` · padrón ${esc(p.anio_poblacion_municipio)}` : "") + `</span>`;
  }
  // contrato del catalogo: licencia en tres estados y caducidad declarada, nunca escondida
  const cat = (window.CATALOGO && window.CATALOGO.capas) ? window.CATALOGO.capas[c.fuenteBase || c.id] : null;
  if(!f?.fecha_dato&&!f?.actualizado){
    pie+='<span class="pd-fuente">Fecha del dato · '+esc(cat?.fecha_dato||"sin declarar")+'</span>';
  }
  if(!cat&&!f?.licencia)pie+='<span class="pd-lic pend">Sin licencia verificada</span>';
  if(cat?.organismo&&!f?.fuente)pie+='<span class="pd-fuente">'+esc(cat.organismo)+'</span>';
  const origenDato=typeof cat?.endpoint==="string"?urlSegura(cat.endpoint):"";
  if(origenDato&&!f?.url)pie+='<a href="'+esc(origenDato)+'" target="_blank" rel="noopener noreferrer">Abrir fuente original ↗</a>';
  if (cat) {
    const est = cat.licencia && cat.licencia.estado;
    if (est === "pendiente")
      pie += `<span class="pd-lic pend">licencia pendiente de evaluar</span>`;
    else if (est === "no")
      pie += `<span class="pd-lic no">no redistribuible</span>`;
    else
      pie += `<span class="pd-lic ok">reutilizable · ${esc((cat.licencia.nombre || "").slice(0, 34))}</span>`;
    if (cat.caducado)
      pie += `<span class="pd-lic cad">dato de hace ${cat.edad_dias} días (TTL ${Math.round(cat.ttl_segundos / 3600)} h)</span>`;
    // jerarquia de la fuente: el dato de un organismo productor manda sobre el de un agregador
    const jt = { 1: "organismo productor", 2: "organismo agregador", 3: "fuente comunitaria" }[cat.jerarquia];
    pie += `<span class="pd-lic ${cat.jerarquia === 1 ? "ok" : (cat.jerarquia === 2 ? "pend" : "cad")}">${jt}</span>`;
    if (cat.kb)
      pie += `<span class="pd-fuente">${cat.kb < 1024 ? cat.kb.toFixed(1) + " KB" : (cat.kb / 1024).toFixed(1) + " MB"}</span>`;
  }
  if (latlng) {
    const la = (latlng.lat !== undefined ? latlng.lat : latlng[0]).toFixed(5);
    const lo = (latlng.lng !== undefined ? latlng.lng : latlng[1]).toFixed(5);
    pie += `<span class="pd-fuente">${la}, ${lo}</span>`;
    pie += `<a href="https://www.google.com/maps?q=${la},${lo}" target="_blank" rel="noopener">Ver en mapa ↗</a>`;
  }

  const familiaLago = /^miteco-agua-iasup-(fosforo-total|grado-trofico)-(202[0124])$/.exec(c.id);
  const linksRegistro = Object.entries(p).filter(([k,v]) =>
    /url|web|enlace|link|fuente|source|ficha|document/i.test(k) &&
    typeof v === "string" && /^https?:\/\//i.test(v.trim()) && urlSegura(v));
  for (const [k,v] of linksRegistro)
    pie += `<a href="${urlSegura(v)}" target="_blank" rel="noopener noreferrer">${esc(k)} ↗</a>`;
  if (!urlSegura(f?.url)) pie += '<span>Sin URL de fuente documentada</span>';
  const btnJson = `<a href="#" id="pd-json">Descargar este dato (JSON) ↓</a>`;
  const btnCsv = `<a href="#" id="pd-csv">${c.carpeta?"Descargar objetos cargados":"Descargar la capa"} (CSV) ↓</a>`;

  const fotoUrl = urlSegura(p.imagen);
  const foto = fotoUrl
    ? `<a class="pd-foto" href="${fotoUrl}" target="_blank" rel="noopener">` +
      `<img src="${fotoUrl}" alt="Imagen de la cámara" referrerpolicy="no-referrer" loading="lazy" ` +
      `onerror="this.parentElement.style.display='none'"></a>`
    : "";

  // si el dato trae CP y no municipio, se resuelve con la tabla local (y se dice)
  const cpVal = p.codigo_postal ? String(p.codigo_postal).padStart(5, "0") : "";
  const resumen = resumenDe(p, c);
  const escalaLocal = c.id==="madrid-barrios" || c.id.startsWith("atlas-barrio-") ? "barrio"
    : c.id==="madrid-distritos" || c.id.startsWith("atlas-distrito-") ? "distrito" : "municipio";
  const codMun = codMunicipio(p) || (c.id.startsWith("madrid-") && /^28[0-9]{3}$/.test(p.codigo) ? String(p.codigo) : null);
  const localId = escalaLocal==="municipio" ? codMun : String(p.codigo);
  const disponible = ({municipio:/^28[0-9]{3}$/,distrito:/^[0-9]{2}$/,barrio:/^[0-9]{3}$/})[escalaLocal].test(localId);
  const ampliar = (clave,titulo) => codMun ? '<details data-ampliar="'+clave+'"><summary>'+titulo+'</summary><div></div></details>' : "";
  // una coordenada municipal no es la de la instalación: se dice en la ficha, no se supone
  const precision = (p.geo_precision === "municipio")
    ? "Coordenada del núcleo municipal, no de la instalación: la distancia real puede ser mayor."
    : null;
  cuerpo.innerHTML =
    `<h3>${esc(titulo)}</h3>` +
    `<div class="pd-cap"><b>${esc(c.grupo)}</b> · ${esc(c.label)}</div>` +
    detalleColor(c,p) +
    (resumen ? `<div class="pd-res">${esc(resumen)}</div>` : "") +
    (disponible ? '<details data-territorio><summary>Ficha del '+escalaLocal+' · '+esc(localId)+'</summary><div></div></details>' : "") +

    foto +
    (c.fichas ? '<details data-ficha><summary>Ficha PISERVI · explotación, vías y servicios</summary><div></div></details>' : "") +
    (hl ? `<div class="pd-hl">${hl}</div>` : "") +
    (familiaLago ? '<details data-serie><summary>Serie histórica · MITECO</summary><div style="white-space:pre-line"></div></details>' : "") +
    '<details data-original><summary>Todos los atributos disponibles</summary></details>' +
    (filas ? `<div class="pd-grid">${filas}</div>` : "") +
    ampliar("local","Población y consumos municipales") +
    ampliar("gis",codMun?.startsWith("28")?"Territorio y tasación de vivienda":"Provincia y comunidad autónoma") +
    ampliar("ine","Renta municipal · INE") +
    (cerca.length
      ? `<div class="pd-sec">A menos de 30 km · capas ya cargadas</div><div class="pd-cerca">` +
        cerca.map(x =>
          `<a href="#" data-ir="${esc(x.capa)}" data-i="${x.i}">` +
          `<span>${esc(x.etiqueta)}${x.etiqueta === x.rotulo ? "" : " <em>· " + esc(x.rotulo) + "</em>"}</span>` +
          `<b>${x.d < 1 ? Math.round(x.d * 1000) + " m" : x.d.toFixed(1) + " km"}</b></a>`).join("") +
        `</div>`
      : "") +
    `<div data-cp-nota></div>` +
    (precision ? `<div class="pd-nota">${precision}</div>` : "") +
    `<div data-fusion></div>` +
    `<div class="pd-pie">${btnJson}${btnCsv}${pie}</div>`;

  const notaCP = cuerpo.querySelector("[data-cp-nota]");
  if (/^[0-5][0-9]{4}$/.test(cpVal) && !p.cod_ine_municipio) {
    tablaCP().then(tabla => {
      const filas = tabla[cpVal], x = filas?.[0];
      if (!x || !notaCP.isConnected) return;
      notaCP.className = "pd-nota";
      notaCP.textContent = "CP " + cpVal + " · " + x[1] + (x[2] ? " (" + x[2] + ")" : "") +
        (x[3] != null ? " · " + nf(x[3]) + " hab (padrón " + (x[4] || "—") + ")" : "") +
        (filas.length > 1 ? " · el CP también toca " + filas.slice(1,4).map(f => f[1]).join(", ") : "");
    }).catch(() => {});
  }
  const fusion = cuerpo.querySelector("[data-fusion]");
  metadatos("fusion").then(d => {
    if (!fusion.isConnected) return;
    const fam = d.familias?.find(f => f.capas.some(x => x.id === c.id));
    if (!fam) return;
    fusion.innerHTML = `<div class="pd-sec">Misma entidad en otras capas · ${fam.capas.length}</div>` +
      fam.capas.filter(x => x.id !== c.id).slice(0,5).map(x =>
        `<div class="pd-k"><span>${esc(x.label)}</span><span>${esc(x.fuente)} · ${esc(x.fecha || "—")}</span></div>`).join("") +
      '<div class="pd-nota">Cada valor conserva su fuente y su fecha.</div>';
  }).catch(() => {});

  // los enlaces de "cerca" abren ESA capa y su ficha: el dato lleva a otro dato
  cuerpo.querySelectorAll("[data-ir]").forEach(a => {
    a.onclick = ev => {
      ev.preventDefault();
      if (window.OpenInfraES && window.OpenInfraES.abrir)
        window.OpenInfraES.abrir(a.dataset.ir, Number(a.dataset.i), Math.max(mapa.getZoom(), 10));
    };
  });

  const original = cuerpo.querySelector("[data-original]");
  original.ontoggle = () => {
    if (original.open && !original.querySelector("pre")) {
      const pre = document.createElement("pre");
      pre.style.cssText = "white-space:pre-wrap;overflow-wrap:anywhere";
      pre.textContent = JSON.stringify(p, null, 2);
      original.append(pre);
    }
  };
  const serie = cuerpo.querySelector("[data-serie]");
  let historico = null;
  if (serie) serie.ontoggle = async () => {
    if (!serie.open || serie.dataset.cargando || historico) return;
    serie.dataset.cargando = "1";
    const salida = serie.querySelector("div");
    salida.textContent = "Consultando…";
    try {
      const resp = await fetch("indicadores/series-" + familiaLago[1] + ".json");
      if (!resp.ok) throw Error(resp.status);
      const d = await resp.json();
      const fila = d.series.find(r => r[0] === String(p.cod_estacion) &&
        r[1] === String(p.cod_parame) && r[2] === String(p.unidades));
      if (!fila) {
        salida.textContent = "Sin serie comparable. " + d.metodo;
        return;
      }
      const valores = Object.fromEntries(d.anios.map((a,i) => [a, fila[3][i]]));
      historico = {valores, unidad:fila[2], fuentes:d.fuentes, metodo:d.metodo};
      salida.textContent = Object.entries(valores).map(([a,v]) =>
        a + " · " + (v == null ? "sin dato" : v + " " + fila[2])).join("\n") + "\n" + d.metodo;
    } catch {
      salida.textContent = "Histórico no disponible. Cierra y abre para reintentar.";
    } finally { delete serie.dataset.cargando; }
  };
  const fichaDet = cuerpo.querySelector("[data-ficha]");
  if (fichaDet) fichaDet.ontoggle = async () => {
    if (!fichaDet.open || fichaDet.dataset.ocupado) return;
    fichaDet.dataset.ocupado = "1";
    const salida = fichaDet.querySelector("div");
    salida.textContent = "Cargando ficha de PISERVI…";
    try {
      if (!FICHAS_AMP[c.fichas])
        FICHAS_AMP[c.fichas] = fetch(c.fichas + "?v=" + encodeURIComponent(VER_DATOS))
          .then(r => { if (!r.ok) throw Error(r.status); return r.json(); });
      const D = await FICHAS_AMP[c.fichas];
      const f = D.fichas && D.fichas[String(p.id)];
      salida.innerHTML = f ? fichaAmpliadaHtml(D, f, p.nombre)
        : "PISERVI no publica ficha de esta instalación.";
      pintaImagenesFicha(salida);
    } catch {
      salida.textContent = "Ficha de PISERVI no disponible. Cierra y abre para reintentar.";
      delete fichaDet.dataset.ocupado;
    }
  };
  const bj = document.getElementById("pd-json");
  if (bj) bj.onclick = ev => {
    ev.preventDefault();
    descargar(`${(c.id || "dato")}.json`,
      JSON.stringify({ capa: c.id, grupo: c.grupo, etiqueta: c.label,
        coordenadas: lat != null && lon != null ? [lon,lat] : null, propiedades: p,
        fuente: f || null, catalogo: cat || null, enlaces: Object.fromEntries(linksRegistro),
        historico }, null, 2),
      "application/json");
  };
  const bc = document.getElementById("pd-csv");
  if (bc) bc.onclick = ev => {
    ev.preventDefault();
    descargarCapa(c);
  };

  panel.hidden = false;
  for (const detalle of cuerpo.querySelectorAll("[data-ampliar]")) {
    detalle.ontoggle=async()=>{
      if (!detalle.open || detalle.dataset.ocupado) return;
      detalle.dataset.ocupado="1";
      const destino=detalle.querySelector("div");
      destino.textContent="Cargando…";
      try {
        if (detalle.dataset.ampliar==="ine") {
          await new Promise(resolve=>pedirIneMunicipio(resolve));
          if (!INE_MUN.datos) throw Error("INE");
          destino.innerHTML=bloqueIne({cod_ine:codMun}) || "Sin dato de renta para este municipio.";
        } else if (detalle.dataset.ampliar==="gis") {
          await fichaTerritorial(codMun,destino);
          if (!referenciasGIS) throw Error("GIS");
        } else {
          await indicadoresLocales(codMun,destino);
          if (!cargaLocal) throw Error("Consumos");
        }
        if (destino.textContent==="Cargando…") destino.textContent="Sin datos municipales disponibles.";
        detalle.ontoggle=null;
      } catch {
        destino.textContent="No disponible. Cierra y abre para reintentar.";
        delete detalle.dataset.ocupado;
      }
    };
  }
  const local = cuerpo.querySelector("[data-territorio]");
  if (local) local.ontoggle=async()=>{
    if (!local.open || local.dataset.ocupado) return;
    local.dataset.ocupado="1";
    const salida=local.querySelector("div");
    salida.textContent="Cargando ficha…";
    try {
      const modulo=await import("./indice/territorios.js?v="+VER_DATOS);
      await modulo.mostrar(salida,escalaLocal,localId,VER_DATOS);
      local.ontoggle=null;
    } catch {
      delete local.dataset.ocupado;
      salida.textContent="Ficha no disponible. Cierra y abre para reintentar.";
    }
  };
  const x = document.getElementById("panel-dato-x");
  if (x) x.onclick = () => { panel.hidden = true; actualizarLeyenda(); };
}


function abrirFicha(p, c, latlng) {
  // en modo «consulta por punto» cualquier clic es «este punto», no la ficha de lo pinzado
  if (MODO_PUNTO) {
    activarModoPunto(false);
    const la = latlng ? (latlng.lat !== undefined ? latlng.lat : latlng[0]) : null;
    const lo = latlng ? (latlng.lng !== undefined ? latlng.lng : latlng[1]) : null;
    if (la !== null && lo !== null) consultaPunto(+Number(la).toFixed(5), +Number(lo).toFixed(5));
    return;
  }
  abrirPanelDato(p, c, latlng);
  // sin popup: el panel de abajo ya muestra el dato y los dos a la vez eran redundantes
  if (c.apiCaudal) consultarCaudal(p);
}

/* Caudal: Open-Meteo Flood (GloFAS), sin clave. Es MODELADO, no aforo oficial:
   el modelo reparte el agua en una malla de ~5 km, no mide en la presa. */
async function consultarCaudal(p) {
  const caja = document.getElementById("caudal-box");
  if (!caja) return;
  const pt = p.punto_aforo;
  if (!pt) { caja.innerHTML = '<div class="cl">Caudal</div><div class="err">sin punto de aforo</div>'; return; }
  try {
    const url = "https://flood-api.open-meteo.com/v1/flood?latitude=" + pt[1] + "&longitude=" + pt[0] +
                "&daily=river_discharge&past_days=7&forecast_days=2";
    const r = await fetch(url);
    const d = await r.json();
    const dias = d.daily.time, vals = d.daily.river_discharge;
    const hoy = new Date().toISOString().slice(0, 10);
    const iHoy = Math.max(0, dias.indexOf(hoy));
    const max = Math.max(...vals.filter(v => v != null), 0.1);
    const barras = vals.map((v, i) =>
      `<i style="height:${v == null ? 2 : Math.max(3, (v / max) * 34)}px" class="${dias[i] === hoy ? "hoy" : ""}" title="${esc(dias[i])}: ${esc(v == null ? "—" : v + " m³/s")}"></i>`).join("");
    caja.innerHTML = '<div class="cl">Caudal modelado (GloFAS)</div>' +
      `<div class="cv">${vals[iHoy] == null ? "—" : nf(vals[iHoy])}<small>m³/s hoy</small></div>` +
      `<div class="spark">${barras}</div>` +
      `<div class="cf">Modelo global, rejilla ~5 km · no es el aforo de la confederación. ` +
      `Punto: ${pt[1].toFixed(3)}, ${pt[0].toFixed(3)}</div>`;
  } catch (e) {
    caja.innerHTML = '<div class="cl">Caudal</div><div class="err">API no disponible ahora mismo</div>';
  }
}


// Solo enviar coordenadas redondeadas al proveedor si se solicita el tiempo.
// El mismo punto conserva la consulta al cambiar el radio o redibujar el panel.
function tiempoPunto(punto, caja) {
  const boton = document.createElement("button");
  boton.type = "button";
  boton.textContent = "Consultar temperatura local · Open-Meteo";
  caja.replaceChildren(boton);
  function mostrar(d) {
    const n = (v, unidad, decimales=1) => Number.isFinite(v) ? v.toLocaleString("es-ES",{maximumFractionDigits:decimales})+" "+unidad : "sin dato";
    const resumen = document.createElement("div");
    resumen.className = "pd-res";
    const titulo = document.createElement("strong");
    titulo.textContent = n(d.temperature_2m,"°C")+" · Sensación "+n(d.apparent_temperature,"°C");
    const fuente = document.createElement("a");
    fuente.href = "https://open-meteo.com/";
    fuente.target = "_blank";
    fuente.rel = "noopener";
    fuente.textContent = "Open-Meteo · CC BY 4.0";
    resumen.append(titulo, document.createElement("br"),
      "Humedad "+n(d.relative_humidity_2m,"%")+" · Viento "+n(d.wind_speed_10m,"km/h"),
      document.createElement("br"), "Rachas "+n(d.wind_gusts_10m,"km/h")+" · Nubes "+n(d.cloud_cover,"%"),
      document.createElement("br"), "Visibilidad "+n(Number.isFinite(d.visibility)?d.visibility/1000:null,"km")+
        " · Irradiancia "+n(d.shortwave_radiation_instant,"W/m²"),
      document.createElement("br"), "Evapotranspiración de referencia "+n(d.et0_fao_evapotranspiration,"mm",2)+
        (Number.isFinite(d.interval)?" en "+d.interval/60+" min":""),
      document.createElement("br"), "Temperatura modelada a 2 m · "+d.time.replace("T"," ")+" UTC · ", fuente);
    caja.replaceChildren(resumen);
  }
  function consultar() {
    boton.disabled = true;
    boton.textContent = "Consultando el tiempo…";
    const params = new URLSearchParams({
      latitude:punto.lat.toFixed(3), longitude:punto.lon.toFixed(3),
      current:"temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,wind_gusts_10m,cloud_cover,visibility,shortwave_radiation_instant,et0_fao_evapotranspiration",
      timezone:"GMT"
    });
    punto.tiempo ??= fetch("https://api.open-meteo.com/v1/forecast?"+params,{signal:AbortSignal.timeout(12000)})
      .then(r=>{if(!r.ok) throw Error(); return r.json()})
      .then(({current:d})=>{
        if (!Number.isFinite(d?.temperature_2m) || !Number.isFinite(Date.parse(d.time+"Z"))) throw Error();
        return d;
      });
    punto.tiempo.then(mostrar).catch(()=>{
      punto.tiempo = null;
      boton.disabled = false;
      boton.textContent = "Tiempo no disponible · Reintentar";
    });
  }
  boton.onclick = consultar;
  if (punto.tiempo) consultar();
}

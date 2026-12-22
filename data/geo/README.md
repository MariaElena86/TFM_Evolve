# data/geo — geometrías del mapa real

Ficheros **versionados en Git** (son GeoJSON/JSON, no capas tabulares, por lo
que no entran en `manifest.sha256`; su integridad la garantiza Git):

| Fichero | Contenido |
| :--- | :--- |
| `coordenadas_tramos.json` | `{tramo_id: {lat, lon, carretera}}`: posición de cada tramo del Gold con hitos kilométricos disponibles. |
| `carreteras.geojson` | `FeatureCollection` de `LineString` con el trazado real de cada carretera (`properties.ref` = código de la vía). |

## Origen y licencia

- **Fuente:** [OpenStreetMap](https://www.openstreetmap.org/) a través de la
  [API Overpass](https://overpass-api.de/), sin clave de acceso.
- **Hitos kilométricos:** nodos `highway=milestone` con etiqueta `distance`
  (= punto kilométrico). Con ellos se sitúa cada tramo interpolando el pk
  medio de su `tramo_id` (`N234_KM460_470` → pk 465) entre los dos hitos que
  lo flanquean.
- **Trazados:** ways `highway` con etiqueta `ref` igual al código de la
  carretera.
- **Licencia:** © colaboradores de OpenStreetMap, **ODbL** (atribución
  obligatoria; se muestra en la propia app y en el script).

## Cómo se generan

```bash
python scripts/fetch_geo_data.py                     # 20 carreteras con más accidentes
python scripts/fetch_geo_data.py --top 30            # más carreteras
python scripts/fetch_geo_data.py --refs N-232 CL-629 # recompletar trazados concretos
```

El script consulta Overpass con varios espejos y reintentos, descarga hitos y
trazados, interpola los pk y reescribe los dos ficheros. Es idempotente.

## Cobertura y limitaciones (honesto)

- Sólo se descargan trazados de las **20 carreteras con más accidentes** del
  Gold (el esquemático de abajo en la app cubre las 348 completas).
- No todas las carreteras tienen hitos kilométricos en OpenStreetMap: sólo
  los tramos de las que sí los tienen reciben coordenada. El resto **no se
  representa en el mapa real** (la app lo indica y sigue visible en el mapa
  esquemático).
- La posición de cada tramo es una **interpolación aproximada** entre hitos,
  no una medición: sirve para localizar visualmente el tramo, no para
  cálculos geodésicos.

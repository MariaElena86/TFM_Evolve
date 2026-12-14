# Sprint 0
Conseguir 100 accidentes geolocalizados de Burgos y demostrarse a uno mismo que puede asociarlos a una carretera y recuperar la meteorología de la fecha correspondiente.

¿Puedo obtener accidentes geolocalizados de Burgos?

url https://www.dgt.es/menusecundario/dgt-en-cifras/dgt-en-cifras-resultados/dgt-en-cifras-detalle/Ficheros-de-microdatos-de-accidentes-con-victimas-2025/
Ficheros de microdatos de accidentes con víctimas 2025

https://www.dgt.es/menusecundario/dgt-en-cifras/dgt-en-cifras-resultados/dgt-en-cifras-detalle/Ficheros-de-microdatos-de-accidentes-con-victimas-2024/
Ficheros de microdatos de accidentes con víctimas 2024

https://datosabiertos.jcyl.es/web/jcyl/set/es/transporte/accidentalidad-carreteras/1284967604431
Accidentalidad por carreteras Castilla y León

1. Busca conjuntos de datos que incluyan:
fecha
hora
latitud
longitud
tipo_accidente

2. Definir los tramos: Dividir en segmentos de 5 o 10 km.
Carretera A1 
Tramos:
A1_KM200_210
A1_KM210_220
A1_KM220_230

3. Obtener geometría de carreteras
   Conseguir LINESTRING de cada carretera
   Usar: OpenStreetMap, Infraestructura de Datos Espaciales de España (IDEE), Cartografía del IGN

4. Asociar cada accidente a un tramo

    accidente	tramo
    1	        A1_220_230
    2	        N120_050_060

5. Descargar datos de meteorología
Usar Open-Meteo, AEMET
Datos:
temperatura
precipitacion
humedad
viento
correspondientes a:
fecha
latitud
longitud

6. Crear variables binarias
Transformar variables
nieve = 1 si: snowfall > 0
lluvia = 1 si: precipitation > 0
visibilidad baja si: humedad > 95%

trabajar inicialmente solo con: nieve, lluvia, noche
y dejar niebla como mejora futura.

7. Construir dataset agregado
Trabaja a nivel: tramo + condición
tramo	     condición	accidentes
A1_220_230	   nieve	     12
A1_220_230	   lluvia	     4
A1_220_230	   noche	     8


8. Crear el índice de vulnerabilidad
Indice = accidentes_condicion / accidentes_totales_tramo
tramo	      condición	   índice
A1_220_230	    nieve	   0.62
A1_220_230	    lluvia	   0.12


9.  Generar etiquetas segun indice
indice entre 0-33% → Bajo
indice entre 33-66% → Medio
indice entre 66-100% → Alto


10. Dataset Estructura final
tramo	         carretera	  nieve	  lluvia	noche	accidentes_historicos	vulnerabilidad
A1_220_230	       A1	        1	    0   	  0	         12	                    Alta
A1_220_230	       A1	        0   	1   	  0     	 4	                    Baja
N120_060_070	  N120	        0	    0	      1	         9	                    Media


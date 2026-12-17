# Tráfico y seguridad vial en España: incidentes DGT

Pipeline Big Data que ingiere incidencias de tráfico en tiempo casi real y microdatos históricos de accidentalidad de la DGT para representarlos gráficamente.

## Características principales
- Ingesta de incidencias DATEX II v3.7 (DGT/NAP), actualización cada pocos minutos (alta frecuencia).
- Ingesta batch de microdatos anuales de accidentes con víctimas (DGT en cifras).
- Despliegue completo en contenedores con Docker Compose.
- (Futuro) Mapa y cuadros de mando de incidentes.

## Tecnologías utilizadas
Python 3.12 (`requests`) dentro de contenedores, Docker / Docker Compose. Almacenamiento inicial en volúmenes de Docker. Candidatas: PostGIS, Kafka, pandas/Spark, Grafana.

## Requisitos previos
Docker 24+ con Docker Compose v2 y Git. No hace falta instalar Python: todo se ejecuta en contenedores.

## Instalación y configuración
```bash
git clone https://github.com/XDaviid258/DGT_DC
cd DGT_DC
docker compose build
```
No se necesitan claves de API ni variables de entorno para las fuentes actuales.

## Guía de uso
```bash
# Prueba: una descarga de incidencias (XML v3.7 -> data/raw/datex2/)
docker compose run --rm ingestor python ingesta/ingesta_streaming_datex2.py --once

# Ingesta continua cada 5 minutos
docker compose up -d ingestor

# Batch: listar y descargar microdatos de accidentes
docker compose run --rm ingestor-batch python ingesta/ingesta_batch_microdatos.py --listar
docker compose --profile batch run --rm ingestor-batch

# Servicios candidatos (PostGIS, Kafka, Grafana)
docker compose --profile full up -d
```
Los datos descargados aparecen en `./data/` (volumen montado, no versionado).

## Estructura del proyecto
```
ingesta/    scripts de obtención de datos
docs/       pipeline.drawio y memoria
tests/      muestras reales (DATEX II v3.7 y RDF) para probar los parsers
data/       datos descargados (no versionado)
Dockerfile, docker-compose.yml
```

## Fases del proyecto
| Fase | Estado |
|---|---|
| Ingesta | Prototipo (Python); Kafka como candidato |
| Almacenamiento | Volúmenes (crudo); PostGIS pendiente |
| Procesado y análisis | Pendiente |
| Presentación | Pendiente |

## Cómo contribuir
Crear una rama, hacer cambios y abrir un Pull Request para revisión del compañero.

## Autores y agradecimientos
Christian Álvarez Martínez y David Domínguez Mejías. Datos: Dirección General de Tráfico (DGT), Punto de Acceso Nacional (NAP).

## Licencia
MIT para el código. Los datos de la DGT se publican bajo sus condiciones de uso/licencia de reutilización.

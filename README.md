# Pirque GP · simulador FPV

**FPV racing simulator by [delaCasa](https://www.youtube.com/@delacasa93), built with Claude Opus 5.6. It runs real Betaflight in your browser.**

![Pista Xibalba en vuelo / Flying the Xibalba track](docs/xibalba_en_vuelo.jpg)

## [Volar ahora en el navegador / Play in your browser](https://opticheave.github.io/pirque-gp-simulador/)

[▶ Vídeo / Video](https://youtu.be/-ZTnSt8Wm2E) · [YouTube](https://www.youtube.com/@delacasa93) · [**Contacto / Contact**](https://forms.gle/vviPioA7ZJWTy8W38) · [Instagram del club](https://www.instagram.com/droneracechile)

*Betaflight 2026.6.2 compiled to WebAssembly, 8 kHz physics and a custom WebGPU renderer. Works in Chrome or Edge on Windows and Mac, with your own USB radio. Play it online (45 MB on first load) or [download the ZIP](https://opticheave.github.io/pirque-gp-simulador/Pirque-GP-simulador-FPV-3.7.zip). The interface is in Spanish. GPL-3.0. Press and brands: use the contact link.*

Simulador de carreras de drones FPV en primera persona, hecho por **delaCasa**, piloto de Drones de Carreras Chile, con Claude Opus 5.6. Corre en Chrome o Edge, en Windows y en Mac, sin instalar nada. Versión 3.7.

- Betaflight 2026.6.2 de verdad, compilado a WebAssembly, con física propia a 8 kHz.
- Tu emisora por USB (EdgeTX u OpenTX). También vale el teclado o un mando de consola.
- Los cuatro drones vienen con los PIDs, filtros y rates de fábrica. Puedes poner tus rates o pegar tu `diff all`.
- Pistas Pirque GP y Xibalba, y un editor para hacer las tuyas.
- Vueltas cronometradas, ranking, fantasmas y carreras en línea de hasta ocho pilotos.

## Volar

Sin descargar nada: [ábrelo en el navegador](https://opticheave.github.io/pirque-gp-simulador/) con Chrome o Edge en un ordenador. Los tiempos y ajustes de la web y los del ZIP se guardan por separado.

Con el ZIP:

1. [Descarga el ZIP](https://opticheave.github.io/pirque-gp-simulador/Pirque-GP-simulador-FPV-3.7.zip) (34 MB) y descomprímelo.
2. En Windows, doble clic en `ABRIR EN WINDOWS`. En Mac, abre `Pirque GP.html` con Google Chrome.
3. El `LEEME.txt` explica la emisora, las teclas, las carreras en línea y qué hacer si va a tirones.

## Construirlo

El núcleo ya va compilado, así que para empaquetar el simulador basta con Python 3:

```bash
python3 app/build.py pirque.html     # todo en un solo archivo
bash app/monta.sh /tmp/pirque        # el ZIP completo (necesita unzip)
```

Con `--propia`, `build.py` usa las configuraciones de los drones de delaCasa en lugar de las de fábrica.

Para recompilar el núcleo hacen falta `ninja`, [emsdk](https://github.com/emscripten-core/emsdk) 7.0.5 y el código de Betaflight:

```bash
git clone --depth 1 -b 2026.6.2 https://github.com/betaflight/betaflight fw/bf
git -C fw/bf apply ../../core/betaflight_2026.6.2.patch
git clone https://github.com/emscripten-core/emsdk tools/emsdk
tools/emsdk/emsdk install 7.0.5 && tools/emsdk/emsdk activate 7.0.5
bash core/b.sh wasm
```

## Qué hay en cada carpeta

| Carpeta | Contenido |
|---|---|
| `core/` | Betaflight adaptado (placa virtual y parche) y la física, en C++ |
| `app/src/` | El juego: gráficos, interfaz, emisora, sonido y carreras en línea |
| `app/mac/` | Lanzador para Mac y lo que acompaña al ZIP |
| `assets/` | Pistas, drones, árboles, texturas, cielos, trazadas y fantasmas, ya generados |
| `env/` | Los programas que generan `assets/` |
| `test/` | Pruebas |

Los programas de `env/` y algunas pruebas son los de trabajo: tienen rutas fijas (`/home/claude/sim`) y piden fotos, planos o modelos que no están aquí. No hacen falta para construir el simulador.

## Autor y contacto

El simulador es de **delaCasa**. Si quieres volar con nosotros en Chile, contar un fallo o proponer algo (también marcas y prensa), escribe con [este formulario](https://forms.gle/vviPioA7ZJWTy8W38). Si lo enseñas en un vídeo o en redes, enlaza el [canal](https://www.youtube.com/@delacasa93).

## Licencia y créditos

El simulador lleva dentro Betaflight, que es GPL-3.0, y se publica con esa misma licencia ([LICENSE](LICENSE)). Puedes usarlo, copiarlo y cambiarlo, pero quien lo redistribuya tiene que mantener el código abierto y la autoría de delaCasa ([AUTORIA.md](AUTORIA.md)).

- [Betaflight](https://github.com/betaflight/betaflight) 2026.6.2, GPL-3.0.
- Fuente del OSD: [HDZero Goggle](https://github.com/hd-zero/hdzero-goggle), MIT ([texto](licencias/HDZero-OSD-MIT.txt)).
- La física está contrastada con los vuelos de [Race Against the Machine](https://github.com/tii-racing/drone-racing-dataset), del laboratorio TII.
- Relieve del horizonte: [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/).

Las marcas que aparecen en puertas, banderas, drones y palas son de sus dueños. Este proyecto no tiene relación con ellos ni cuenta con su patrocinio.

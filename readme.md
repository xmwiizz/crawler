# 🔍 Automatic Gateway & Dorking Crawler

Esta es una herramienta que armé especialmente para buscar páginas de manera automática. Utiliza técnicas avanzadas de **Dorking** para localizar, analizar y clasificar formularios de pago y pasarelas en tiempo real de forma masiva.

## ✨ ¿Cómo funciona?

El script actúa como un motor de búsqueda inteligente que:
1.  **Construye Dorks:** Combina frases clave (`card number`, `cvv`), rutas específicas (`/donate`, `/checkout`) y filtros para excluir sitios basura (GitHub, Reddit).
2.  **Escaneo de Rayos X:** Entra en cada sitio para detectar si usa **Stripe, PayPal, Authorize.Net**, entre otros.
3.  **Análisis de Seguridad:** Verifica si el sitio tiene protecciones como **Cloudflare, WAF o Captchas**.
4.  **Clasificación Automática:** Guarda los resultados en archivos CSV separados por el tipo de pasarela encontrada.

## 🛠️ Instalación y Requisitos

Para usar esta herramienta, necesitas tener instalado Python y las siguientes librerías:

```bash
pip install curl_cffi fake_useragent ddgs beautifulsoup4
```

## 🚀 Uso y Argumentos

Puedes ejecutar el script desde la terminal usando diferentes comandos para ajustar la búsqueda:

| Argumento | Descripción | Ejemplo |
| :--- | :--- | :--- |
| `--num-dorks` | Cantidad de búsquedas únicas a generar | `--num-dorks 1000` |
| `--max-results` | Cuántas URLs extraer por cada dork | `--max-results 50` |
| `--workers` | Número de hilos (velocidad) | `--workers 30` |
| `--use-proxies` | Activar uso de `proxies.txt` (yes/no) | `--use-proxies yes` |
| `--sleep` | Tiempo de espera entre peticiones | `--sleep 1.5` |

### Ejemplo de ejecución rápida:

```bash
python crawler.py --num-dorks 500 --workers 40 --use-proxies yes
```

## 📂 Organización de Resultados

  * **Carpeta `gateways/`**: Contiene archivos CSV organizados por el nombre de la pasarela (ej: `Stripe.csv`).
  * **`candidates.csv`**: Un resumen de todos los sitios que contienen formularios de pago completos.
  * **`inline_server_log.txt`**: Registro técnico detallado de cada análisis.

-----

## 📬 Contact Me

Si tienes alguna duda o quieres mejorar esta herramienta, contáctame por Telegram:

[<img src="https://img.shields.io/badge/Telegram-26A5E4?style=for-the-badge&logo=telegram&logoColor=white">](https://t.me/xmwiizz)

-----

> **Aviso Legal:** Esta herramienta fue creada exclusivamente para fines educativos y auditorías de seguridad ética. El uso de este script para actividades ilícitas es responsabilidad total del usuario.

```
# GitHub Activity CLI

Cliente de línea de comandos simple que obtiene y muestra la actividad reciente de un usuario de GitHub usando únicamente la librería estándar de Python.

---

## Descripción

Este proyecto proporciona una pequeña CLI (`github_activity.py`) que consulta la API pública de GitHub para obtener los eventos recientes de un usuario y los muestra en la terminal en formato legible.

Objetivos principales:

* Practicar consumo de APIs REST y manejo de JSON.
* Construir una aplicación CLI sencilla con `argparse`.
* Manejar errores y límites de la API con elegancia.

---

## Características

* Ejecutable desde la terminal:

  ```bash
  python github_activity.py <username>
  ```
* Opciones:

  * `-n, --num` — número máximo de eventos a mostrar (por defecto: 10).
  * `--type` — filtrar por tipo de evento (ej.: `PushEvent`, `IssuesEvent`, `WatchEvent`).
* Formatea varios tipos de eventos comunes (push, issues, PRs, watch/star, fork, create, delete, release).
* Muestra fecha/hora del evento en UTC.
* Soporta token de GitHub vía variable de entorno `GITHUB_TOKEN` para aumentar el límite de peticiones.
* No requiere dependencias externas (solo biblioteca estándar de Python).

---

## Requisitos

* Python 3.8+ (probado con 3.8, 3.9 y 3.10)
* Conexión a Internet para consultar la API de GitHub

---

## Instalación / Uso rápido

1. Clona o descarga este repositorio y sitúate en la carpeta del proyecto.
2. Guarda el script como `github_activity.py`.
3. Ejecuta desde la terminal:

```bash
python github_activity.py <username>
```

Ejemplos:

```bash
python github_activity.py octocat
python github_activity.py torvalds -n 5
python github_activity.py youruser --type PushEvent
```

Si quieres evitar límites estrictos durante pruebas intensivas, crea un token personal de GitHub y expórtalo en tu entorno:

```bash
export GITHUB_TOKEN=ghp_xxx   # Linux / macOS (bash/zsh)
setx GITHUB_TOKEN ghp_xxx     # Windows (PowerShell/Command Prompt puede variar)
```

El script añadirá automáticamente la cabecera `Authorization: token ...` si encuentra la variable.

---

## Ejemplo de salida

```
- 2025-08-20 14:23:01 UTC — Pushed 2 commits to octocat/Hello-World — "Fix typo in README"
- 2025-08-20 12:03:54 UTC — Starred octocat/Hello-World
- 2025-08-19 18:41:10 UTC — Forked octocat/Hello-World → yourname/Hello-World
```

(La salida real dependerá de la actividad pública del usuario consultado.)

---

## Manejo de errores y notas

* **Usuario no encontrado (404)**: el script informa y sale con código de error.
* **Rate limit**: sin token, GitHub limita a \~60 peticiones/hora por IP. Si excedes el límite el script intenta detectar el mensaje y lo informa.
* **Conexión/Timeout**: se captura `URLError` y muestra un mensaje amigable.
* **Respuesta inesperada**: si la API devuelve algo distinto de una lista de eventos, el script lo notifica.

---

## Desarrollo y pruebas

* Para probar localmente, simplemente ejecuta el script con distintos usuarios y opciones.
* Añade `print()` o logging si necesitas depurar la respuesta cruda de la API.
* Se recomienda usar un token personal al desarrollar para no toparte con el `rate limit` repetidamente.

---

## Ideas futuras / mejoras

* Hacer el paquete instalable (`pyproject.toml` / `setup.py`) y registrar un entry point `github-activity`.
* Implementar cache local (archivo JSON) para reducir peticiones repetidas.
* Añadir paginación para obtener más de los eventos retornados en la primera página.
* Agregar color (ANSI) para mejorar la legibilidad en la terminal.
* Exportar la salida a formatos como JSON, CSV o Markdown (`--format json`).
* Añadir tests unitarios para `format_event` y `fetch_events` (mockeando la respuesta HTTP).

---

## Licencia

Licencia MIT — si quieres que incluya un archivo `LICENSE` lo puedo generar también.

---

## Autor

Juan Pablo Martínez (puedes editar este campo con tu nombre, correo y enlace a GitHub si lo deseas).

---

Si quieres que convierta esto en `README.md`, que lo traduzca al inglés, o que agregue badges y una sección de `Contributing` más formal, dímelo y lo actualizo.

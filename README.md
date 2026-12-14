# Reto B - Mesas Sectoriales

Aplicación web sencilla con Python, Flask y MySQL 8.0.16 o superior.

## Instalación
1. Ejecuta `database/mesas_sectoriales.sql` en MySQL Workbench o phpMyAdmin.
2. Crea y activa un entorno virtual:
   - Windows: `python -m venv venv`
   - CMD: `venv\Scripts\activate`
   - PowerShell: `venv\Scripts\Activate.ps1`
3. Instala dependencias: `pip install -r requirements.txt`
4. Copia `.env.example` como `.env` y configura los datos de conexión MySQL.
5. Ejecuta `python app.py`.
6. Abre `http://127.0.0.1:5000`.

## Funciones
- Panel de indicadores.
- Registro y listado de organizaciones.
- Contacto principal y contactos adicionales.
- Validación de duplicados por nombre y país.
- Filtros por nombre, estado y sector.
- Actualización de estado e historial automático.
- Registro de comunicaciones y observaciones.
- Programación y cierre de seguimientos; identificación de vencidos.
- Borradores de acercamiento sin envío automático.
- Reportes filtrados y descarga CSV.

## Estructura
```text
reto_b_mesas_sectoriales/
├── app.py
├── config.py
├── database.py
├── requirements.txt
├── .env.example
├── README.md
├── database/mesas_sectoriales.sql
├── templates/
└── static/css/estilos.css
```

## Notas
- La tabla `usuario` entregada no contiene contraseña; por eso esta versión no implementa login.
- Para la demostración se usa el usuario inicial con ID 1 como responsable.
- Sectores y mesas iniciales son datos de ejemplo.
- Los borradores no se envían automáticamente.
- El módulo de relación organización-mesa y pertinencia ya existe en la base de datos, pero su pantalla de administración se deja para una ampliación.

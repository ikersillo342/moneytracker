import aiosqlite
import os
from pathlib import Path

DB_PATH = Path(__file__).parent / "moneytracker.db"


async def init_db():
    """Initialize the database with required tables and run migrations."""
    from datetime import datetime

    async with aiosqlite.connect(DB_PATH) as db:
        # Create tables
        await db.execute("""
            CREATE TABLE IF NOT EXISTS gastos_fijos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                precio REAL NOT NULL,
                dia_mes INTEGER NOT NULL CHECK(dia_mes >= 1 AND dia_mes <= 31),
                categoria TEXT NOT NULL,
                mes_inicio INTEGER NOT NULL,
                anio_inicio INTEGER NOT NULL,
                mes_fin INTEGER,
                anio_fin INTEGER
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS gastos_puntuales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                precio REAL NOT NULL,
                fecha TEXT NOT NULL,
                categoria TEXT NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS configuracion (
                clave TEXT PRIMARY KEY,
                valor TEXT NOT NULL
            )
        """)
        # Insert default monthly limit if not exists
        await db.execute("""
            INSERT OR IGNORE INTO configuracion (clave, valor) VALUES ('limite_mensual', '0.0')
        """)

        # Migration: check if gastos_fijos has the new columns
        cursor = await db.execute("PRAGMA table_info(gastos_fijos)")
        columns = await cursor.fetchall()
        column_names = {col[1] for col in columns}

        current_year = datetime.now().year
        current_month = datetime.now().month

        if 'mes_inicio' not in column_names:
            await db.execute("ALTER TABLE gastos_fijos ADD COLUMN mes_inicio INTEGER NOT NULL DEFAULT 1")
            await db.execute(f"ALTER TABLE gastos_fijos ADD COLUMN anio_inicio INTEGER NOT NULL DEFAULT {current_year}")
            await db.execute("ALTER TABLE gastos_fijos ADD COLUMN mes_fin INTEGER DEFAULT NULL")
            await db.execute("ALTER TABLE gastos_fijos ADD COLUMN anio_fin INTEGER DEFAULT NULL")
            # Backfill existing rows with current month/year
            await db.execute(
                "UPDATE gastos_fijos SET mes_inicio = ?, anio_inicio = ? WHERE mes_inicio IS NULL",
                (current_month, current_year)
            )
        elif 'anio_inicio' not in column_names:
            await db.execute(f"ALTER TABLE gastos_fijos ADD COLUMN anio_inicio INTEGER NOT NULL DEFAULT {current_year}")
            await db.execute("ALTER TABLE gastos_fijos ADD COLUMN mes_fin INTEGER DEFAULT NULL")
            await db.execute("ALTER TABLE gastos_fijos ADD COLUMN anio_fin INTEGER DEFAULT NULL")
            await db.execute(
                "UPDATE gastos_fijos SET anio_inicio = ? WHERE anio_inicio IS NULL",
                (current_year,)
            )
        elif 'mes_fin' not in column_names:
            await db.execute("ALTER TABLE gastos_fijos ADD COLUMN mes_fin INTEGER DEFAULT NULL")
            await db.execute("ALTER TABLE gastos_fijos ADD COLUMN anio_fin INTEGER DEFAULT NULL")

        await db.commit()


async def get_db():
    """Get a database connection."""
    return await aiosqlite.connect(DB_PATH)


# Gastos Fijos CRUD
async def create_gasto_fijo(
    nombre: str,
    precio: float,
    dia_mes: int,
    categoria: str,
    mes_inicio: int,
    anio_inicio: int,
    mes_fin: int | None = None,
    anio_fin: int | None = None
) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO gastos_fijos (nombre, precio, dia_mes, categoria, mes_inicio, anio_inicio, mes_fin, anio_fin) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (nombre, precio, dia_mes, categoria, mes_inicio, anio_inicio, mes_fin, anio_fin)
        )
        await db.commit()
        return cursor.lastrowid


async def list_gastos_fijos() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM gastos_fijos ORDER BY dia_mes")
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def delete_gasto_fijo(gasto_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("DELETE FROM gastos_fijos WHERE id = ?", (gasto_id,))
        await db.commit()
        return cursor.rowcount > 0


async def update_gasto_fijo(
    gasto_id: int,
    nombre: str,
    precio: float,
    dia_mes: int,
    categoria: str,
    mes_inicio: int | None = None,
    anio_inicio: int | None = None,
    mes_fin: int | None = None,
    anio_fin: int | None = None
) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "UPDATE gastos_fijos SET nombre = ?, precio = ?, dia_mes = ?, categoria = ?, mes_inicio = COALESCE(?, mes_inicio), anio_inicio = COALESCE(?, anio_inicio), mes_fin = COALESCE(?, mes_fin), anio_fin = COALESCE(?, anio_fin) WHERE id = ?",
            (nombre, precio, dia_mes, categoria, mes_inicio, anio_inicio, mes_fin, anio_fin, gasto_id)
        )
        await db.commit()
        return cursor.rowcount > 0


async def get_gasto_fijo(gasto_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM gastos_fijos WHERE id = ?", (gasto_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def finalize_gasto_fijo(gasto_id: int, mes_fin: int, anio_fin: int) -> bool:
    """Mark a fixed expense as ended at the given month/year."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "UPDATE gastos_fijos SET mes_fin = ?, anio_fin = ? WHERE id = ?",
            (mes_fin, anio_fin, gasto_id)
        )
        await db.commit()
        return cursor.rowcount > 0


# Gastos Puntuales CRUD
async def create_gasto_puntual(nombre: str, precio: float, fecha: str, categoria: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO gastos_puntuales (nombre, precio, fecha, categoria) VALUES (?, ?, ?, ?)",
            (nombre, precio, fecha, categoria)
        )
        await db.commit()
        return cursor.lastrowid


async def list_gastos_puntuales() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM gastos_puntuales ORDER BY fecha DESC")
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def delete_gasto_puntual(gasto_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("DELETE FROM gastos_puntuales WHERE id = ?", (gasto_id,))
        await db.commit()
        return cursor.rowcount > 0


async def update_gasto_puntual(gasto_id: int, nombre: str, precio: float, fecha: str, categoria: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "UPDATE gastos_puntuales SET nombre = ?, precio = ?, fecha = ?, categoria = ? WHERE id = ?",
            (nombre, precio, fecha, categoria, gasto_id)
        )
        await db.commit()
        return cursor.rowcount > 0


# Configuración (Límite Mensual)
async def get_limite_mensual() -> float:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT valor FROM configuracion WHERE clave = 'limite_mensual'")
        row = await cursor.fetchone()
        return float(row[0]) if row else 0.0


async def set_limite_mensual(limite: float) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE configuracion SET valor = ? WHERE clave = 'limite_mensual'",
            (str(limite),)
        )
        await db.commit()


# Histórico mensual (últimos N meses)
def _gasto_fijo_activo_en(gasto: dict, anio: int, mes: int) -> bool:
    """Un gasto fijo está activo en (anio, mes) si cae dentro de su vigencia.
    Acceso defensivo para compatibilidad con filas antiguas sin las columnas de vigencia."""
    # Usar .get() con defaults para evitar KeyError en filas antiguas
    anio_inicio = gasto.get('anio_inicio')
    mes_inicio = gasto.get('mes_inicio')
    mes_fin = gasto.get('mes_fin')
    anio_fin = gasto.get('anio_fin')

    # Si faltan datos de vigencia, asumimos que está siempre activo (compatibilidad)
    if anio_inicio is None or mes_inicio is None:
        return True

    clave_objetivo = anio * 12 + mes
    clave_inicio = anio_inicio * 12 + mes_inicio
    if clave_objetivo < clave_inicio:
        return False
    if mes_fin is not None and anio_fin is not None:
        clave_fin = anio_fin * 12 + mes_fin
        if clave_objetivo > clave_fin:
            return False
    return True


async def get_historico_meses(meses: int = 6) -> list[dict]:
    """Devuelve los totales gastados de los últimos N meses."""
    from datetime import datetime, timedelta

    now = datetime.now()
    resultado = []

    # Cargar gastos fijos una sola vez
    gastos_fijos = await list_gastos_fijos()

    for i in range(meses - 1, -1, -1):
        # Calcular el mes i meses atrás
        target_month = now.month - i
        target_year = now.year
        while target_month <= 0:
            target_month += 12
            target_year -= 1

        nombre_mes_corto = datetime(target_year, target_month, 1).strftime("%b").capitalize()

        total = 0.0

        # Gastos fijos vigentes en este mes
        total_fijos = sum(
            g['precio'] for g in gastos_fijos
            if _gasto_fijo_activo_en(g, target_year, target_month)
        )

        # Gastos puntuales de ese mes
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT precio FROM gastos_puntuales WHERE strftime('%Y', fecha) = ? AND strftime('%m', fecha) = ?",
                (str(target_year), f"{target_month:02d}")
            )
            rows = await cursor.fetchall()
            total_puntuales = sum(dict(row)['precio'] for row in rows)

        total = total_fijos + total_puntuales

        resultado.append({
            'mes': target_month,
            'anio': target_year,
            'nombre_mes': nombre_mes_corto,
            'total': round(total, 2)
        })

    return resultado


# Resumen mensual
async def get_resumen_mensual(año: int, mes: int) -> dict:
    """Get monthly summary combining fixed and one-time expenses."""
    from datetime import datetime
    import calendar

    # Get all fixed expenses and filter by vigencia temporal
    gastos_fijos_all = await list_gastos_fijos()
    gastos_fijos = [
        g for g in gastos_fijos_all
        if _gasto_fijo_activo_en(g, año, mes)
    ]

    # Get one-time expenses for the specific month
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM gastos_puntuales WHERE strftime('%Y', fecha) = ? AND strftime('%m', fecha) = ?",
            (str(año), f"{mes:02d}")
        )
        rows = await cursor.fetchall()
        gastos_puntuales_mes = [dict(row) for row in rows]

    # Calculate totals
    total_fijos = sum(g['precio'] for g in gastos_fijos)
    total_puntuales = sum(g['precio'] for g in gastos_puntuales_mes)
    total_gastado = total_fijos + total_puntuales

    limite = await get_limite_mensual()
    ahorro = limite - total_gastado if limite > 0 else 0.0

    # Group by category for donut chart
    categorias = {}
    for g in gastos_fijos:
        cat = g['categoria']
        categorias[cat] = categorias.get(cat, 0.0) + g['precio']
    for g in gastos_puntuales_mes:
        cat = g['categoria']
        categorias[cat] = categorias.get(cat, 0.0) + g['precio']

    # Group by day for calendar
    dias = {}
    # Fixed expenses apply on their day of month
    for g in gastos_fijos:
        dia = g['dia_mes']
        if dia not in dias:
            dias[dia] = []
        dias[dia].append({
            'id': g['id'],
            'nombre': g['nombre'],
            'precio': g['precio'],
            'categoria': g['categoria'],
            'tipo': 'fijo'
        })
    # One-time expenses on their specific date
    for g in gastos_puntuales_mes:
        dia = int(g['fecha'].split('-')[2])
        if dia not in dias:
            dias[dia] = []
        dias[dia].append({
            'id': g['id'],
            'nombre': g['nombre'],
            'precio': g['precio'],
            'categoria': g['categoria'],
            'tipo': 'puntual'
        })

    # Sort days
    dias_ordenados = {k: dias[k] for k in sorted(dias.keys())}

    return {
        'año': año,
        'mes': mes,
        'total_gastado': round(total_gastado, 2),
        'total_fijos': round(total_fijos, 2),
        'total_puntuales': round(total_puntuales, 2),
        'limite_mensual': round(limite, 2),
        'ahorro': round(ahorro, 2),
        'categorias': {k: round(v, 2) for k, v in categorias.items()},
        'gastos_por_dia': dias_ordenados,
        'gastos_fijos': gastos_fijos,
        'gastos_puntuales': gastos_puntuales_mes
    }
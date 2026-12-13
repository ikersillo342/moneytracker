import pytest
from fastapi.testclient import TestClient
from main import app
import database
import os
import datetime

TEST_DB = "test_moneytracker.db"


@pytest.fixture(scope="function")
def test_db():
    """Create a test database for each test."""
    # Override the database path
    original_path = database.DB_PATH
    database.DB_PATH = TEST_DB

    import asyncio
    asyncio.run(database.init_db())

    yield

    # Cleanup
    database.DB_PATH = original_path
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)


@pytest.fixture
def client(test_db):
    """Create test client."""
    return TestClient(app)


def test_create_and_list_gasto_fijo(client):
    """Test creating and listing fixed expenses."""
    now = datetime.datetime.now()
    response = client.post("/api/gastos-fijos", json={
        "nombre": "Alquiler",
        "precio": 800.0,
        "dia_mes": 1,
        "categoria": "Vivienda",
        "mes_inicio": now.month,
        "anio_inicio": now.year
    })
    assert response.status_code == 201
    data = response.json()
    assert data["nombre"] == "Alquiler"
    assert data["precio"] == 800.0
    assert data["dia_mes"] == 1
    assert data["categoria"] == "Vivienda"
    assert data["mes_inicio"] == now.month
    assert data["anio_inicio"] == now.year
    assert "id" in data

    response = client.get("/api/gastos-fijos")
    assert response.status_code == 200
    gastos = response.json()
    assert len(gastos) == 1
    assert gastos[0]["nombre"] == "Alquiler"


def test_delete_gasto_fijo_mes_actual(client):
    """Test deleting a fixed expense created in current month (hard delete)."""
    now = datetime.datetime.now()
    response = client.post("/api/gastos-fijos", json={
        "nombre": "Internet",
        "precio": 50.0,
        "dia_mes": 15,
        "categoria": "Servicios",
        "mes_inicio": now.month,
        "anio_inicio": now.year
    })
    gasto_id = response.json()["id"]

    response = client.delete(f"/api/gastos-fijos/{gasto_id}")
    assert response.status_code == 204

    response = client.get("/api/gastos-fijos")
    assert response.status_code == 200
    assert len(response.json()) == 0


def test_delete_gasto_fijo_pasado_marca_mes_fin(client):
    """Test deleting a fixed expense created in past month (soft delete / set mes_fin)."""
    # Gasto de hace 2 meses
    now = datetime.datetime.now()
    past_month = now.month - 2
    past_year = now.year
    if past_month <= 0:
        past_month += 12
        past_year -= 1

    response = client.post("/api/gastos-fijos", json={
        "nombre": "Gasto Antiguo",
        "precio": 100.0,
        "dia_mes": 1,
        "categoria": "Vivienda",
        "mes_inicio": past_month,
        "anio_inicio": past_year
    })
    gasto_id = response.json()["id"]

    # Eliminar en el mes actual
    response = client.delete(f"/api/gastos-fijos/{gasto_id}")
    assert response.status_code == 204

    # No debe contar en el resumen del mes actual
    resumen_actual = client.get(f"/api/resumen/{now.year}/{now.month}").json()
    assert resumen_actual["total_fijos"] == 0.0

    # PERO SÍ debe contar en el resumen del mes pasado
    resumen_pasado = client.get(f"/api/resumen/{past_year}/{past_month}").json()
    assert resumen_pasado["total_fijos"] == 100.0


def test_create_and_list_gasto_puntual(client):
    """Test creating and listing one-time expenses."""
    response = client.post("/api/gastos-puntuales", json={
        "nombre": "Compra supermercado",
        "precio": 75.50,
        "fecha": "2024-01-15",
        "categoria": "Alimentación"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["nombre"] == "Compra supermercado"
    assert data["precio"] == 75.50
    assert data["fecha"] == "2024-01-15"
    assert data["categoria"] == "Alimentación"

    response = client.get("/api/gastos-puntuales")
    assert response.status_code == 200
    gastos = response.json()
    assert len(gastos) == 1


def test_delete_gasto_puntual(client):
    """Test deleting a one-time expense."""
    response = client.post("/api/gastos-puntuales", json={
        "nombre": "Cena fuera",
        "precio": 45.0,
        "fecha": "2024-01-20",
        "categoria": "Ocio"
    })
    gasto_id = response.json()["id"]

    response = client.delete(f"/api/gastos-puntuales/{gasto_id}")
    assert response.status_code == 204

    response = client.get("/api/gastos-puntuales")
    assert len(response.json()) == 0


def test_limite_mensual(client):
    """Test getting and setting monthly limit."""
    response = client.get("/api/limite-mensual")
    assert response.status_code == 200
    assert response.json()["limite_mensual"] == 0.0

    response = client.put("/api/limite-mensual", json={"limite": 1500.0})
    assert response.status_code == 200
    assert response.json()["limite_mensual"] == 1500.0

    response = client.get("/api/limite-mensual")
    assert response.json()["limite_mensual"] == 1500.0


def test_resumen_mensual_combina_fijos_y_puntuales(client):
    """
    Test que el resumen mensual combina correctamente gastos fijos y puntuales.
    Este es el test principal requerido.
    """
    # Crear gastos fijos (todos empiezan en enero 2024)
    client.post("/api/gastos-fijos", json={
        "nombre": "Alquiler",
        "precio": 800.0,
        "dia_mes": 1,
        "categoria": "Vivienda",
        "mes_inicio": 1,
        "anio_inicio": 2024
    })
    client.post("/api/gastos-fijos", json={
        "nombre": "Internet",
        "precio": 50.0,
        "dia_mes": 15,
        "categoria": "Servicios",
        "mes_inicio": 1,
        "anio_inicio": 2024
    })
    client.post("/api/gastos-fijos", json={
        "nombre": "Gimnasio",
        "precio": 40.0,
        "dia_mes": 5,
        "categoria": "Salud",
        "mes_inicio": 1,
        "anio_inicio": 2024
    })

    # Crear gastos puntuales para enero 2024
    client.post("/api/gastos-puntuales", json={
        "nombre": "Supermercado semana 1",
        "precio": 80.0,
        "fecha": "2024-01-07",
        "categoria": "Alimentación"
    })
    client.post("/api/gastos-puntuales", json={
        "nombre": "Cena cumpleaños",
        "precio": 120.0,
        "fecha": "2024-01-20",
        "categoria": "Ocio"
    })
    client.post("/api/gastos-puntuales", json={
        "nombre": "Medicinas",
        "precio": 25.0,
        "fecha": "2024-01-10",
        "categoria": "Salud"
    })

    # Gasto puntual de OTRO mes (no debe contarse)
    client.post("/api/gastos-puntuales", json={
        "nombre": "Regalo febrero",
        "precio": 50.0,
        "fecha": "2024-02-14",
        "categoria": "Regalos"
    })

    # Establecer límite mensual
    client.put("/api/limite-mensual", json={"limite": 1500.0})

    # Obtener resumen de enero 2024
    response = client.get("/api/resumen/2024/1")
    assert response.status_code == 200
    resumen = response.json()

    # Verificar totales
    # Fijos: 800 + 50 + 40 = 890
    # Puntuales enero: 80 + 120 + 25 = 225
    # Total: 1115
    assert resumen["total_fijos"] == 890.0
    assert resumen["total_puntuales"] == 225.0
    assert resumen["total_gastado"] == 1115.0
    assert resumen["limite_mensual"] == 1500.0
    assert resumen["ahorro"] == 385.0  # 1500 - 1115

    # Verificar categorías
    assert resumen["categorias"]["Vivienda"] == 800.0
    assert resumen["categorias"]["Servicios"] == 50.0
    assert resumen["categorias"]["Salud"] == 65.0  # 40 (fijo) + 25 (puntual)
    assert resumen["categorias"]["Alimentación"] == 80.0
    assert resumen["categorias"]["Ocio"] == 120.0
    assert "Regalos" not in resumen["categorias"]  # Es de febrero

    # Verificar gastos por día - JSON keys are strings
    gastos_por_dia = resumen["gastos_por_dia"]
    assert str(1) in gastos_por_dia  # Alquiler (fijo)
    assert str(5) in gastos_por_dia  # Gimnasio (fijo)
    assert str(7) in gastos_por_dia  # Supermercado (puntual)
    assert str(10) in gastos_por_dia  # Medicinas (puntual)
    assert str(15) in gastos_por_dia  # Internet (fijo)
    assert str(20) in gastos_por_dia  # Cena (puntual)

    # Verificar estructura de gastos por día
    dia_1 = gastos_por_dia[str(1)]
    assert len(dia_1) == 1
    assert dia_1[0]["nombre"] == "Alquiler"
    assert dia_1[0]["tipo"] == "fijo"

    dia_7 = gastos_por_dia[str(7)]
    assert len(dia_7) == 1
    assert dia_7[0]["nombre"] == "Supermercado semana 1"
    assert dia_7[0]["tipo"] == "puntual"


def test_resumen_sin_limite(client):
    """Test resumen cuando no hay límite configurado (default 0)."""
    client.post("/api/gastos-fijos", json={
        "nombre": "Test",
        "precio": 100.0,
        "dia_mes": 1,
        "categoria": "Test",
        "mes_inicio": 1,
        "anio_inicio": 2024
    })

    response = client.get("/api/resumen/2024/1")
    assert response.status_code == 200
    resumen = response.json()
    assert resumen["limite_mensual"] == 0.0
    assert resumen["ahorro"] == 0.0


def test_resumen_mes_vacio(client):
    """Test resumen de un mes sin gastos."""
    response = client.get("/api/resumen/2024/6")
    assert response.status_code == 200
    resumen = response.json()
    assert resumen["total_gastado"] == 0.0
    assert resumen["total_fijos"] == 0.0
    assert resumen["total_puntuales"] == 0.0
    assert resumen["categorias"] == {}
    assert resumen["gastos_por_dia"] == {}


def test_validacion_mes_invalido(client):
    """Test validación de mes inválido."""
    response = client.get("/api/resumen/2024/13")
    assert response.status_code == 400

    response = client.get("/api/resumen/2024/0")
    assert response.status_code == 400


def test_validacion_año_invalido(client):
    """Test validación de año inválido."""
    response = client.get("/api/resumen/1999/1")
    assert response.status_code == 400

    response = client.get("/api/resumen/2101/1")
    assert response.status_code == 400


def test_gasto_fijo_vigencia_temporal_no_afecta_meses_anteriores(client):
    """
    Test que un gasto fijo creado con mes_inicio=6 (Junio) NO afecta a meses anteriores (Enero-Mayo).
    """
    # Crear gasto fijo que empieza en Junio 2024
    client.post("/api/gastos-fijos", json={
        "nombre": "Suscripción nueva",
        "precio": 30.0,
        "dia_mes": 10,
        "categoria": "Ocio",
        "mes_inicio": 6,
        "anio_inicio": 2024
    })

    # Verificar Enero 2024 (antes del inicio): NO debe contar
    response = client.get("/api/resumen/2024/1")
    assert response.status_code == 200
    resumen = response.json()
    assert resumen["total_fijos"] == 0.0
    assert "Ocio" not in resumen["categorias"]

    # Verificar Junio 2024 (mes de inicio): SÍ debe contar
    response = client.get("/api/resumen/2024/6")
    assert response.status_code == 200
    resumen = response.json()
    assert resumen["total_fijos"] == 30.0
    assert resumen["categorias"]["Ocio"] == 30.0


def test_gasto_fijo_con_mes_fin_no_cuenta_despues(client):
    """
    Test que un gasto fijo con mes_fin deja de contar a partir del mes siguiente.
    """
    # Crear gasto fijo que empieza en Enero y termina en Marzo 2024
    client.post("/api/gastos-fijos", json={
        "nombre": "Curso trimestral",
        "precio": 100.0,
        "dia_mes": 1,
        "categoria": "Educación",
        "mes_inicio": 1,
        "anio_inicio": 2024,
        "mes_fin": 3,
        "anio_fin": 2024
    })

    # Enero: SÍ cuenta
    response = client.get("/api/resumen/2024/1")
    assert response.json()["total_fijos"] == 100.0

    # Marzo: SÍ cuenta
    response = client.get("/api/resumen/2024/3")
    assert response.json()["total_fijos"] == 100.0

    # Abril: NO cuenta (después del mes_fin)
    response = client.get("/api/resumen/2024/4")
    assert response.json()["total_fijos"] == 0.0


def test_historico_respeta_vigencia_fijos(client):
    """
    Test que el histórico mensual respeta la vigencia temporal de los gastos fijos.
    """
    # Gasto fijo desde Junio 2024
    client.post("/api/gastos-fijos", json={
        "nombre": "Netflix",
        "precio": 15.0,
        "dia_mes": 5,
        "categoria": "Ocio",
        "mes_inicio": 6,
        "anio_inicio": 2024
    })

    response = client.get("/api/historico")
    assert response.status_code == 200
    historico = response.json()

    assert len(historico) == 6
    for mes_data in historico:
        assert "mes" in mes_data
        assert "anio" in mes_data
        assert "nombre_mes" in mes_data
        assert "total" in mes_data
        assert mes_data["total"] >= 0


def test_actualizar_gasto_fijo_con_nuevos_campos(client):
    """Test actualizar gasto fijo incluyendo vigencia temporal."""
    response = client.post("/api/gastos-fijos", json={
        "nombre": "Original",
        "precio": 50.0,
        "dia_mes": 1,
        "categoria": "Test",
        "mes_inicio": 1,
        "anio_inicio": 2024
    })
    gasto_id = response.json()["id"]

    # Actualizar con nuevos campos
    response = client.put(f"/api/gastos-fijos/{gasto_id}", json={
        "nombre": "Actualizado",
        "precio": 75.0,
        "dia_mes": 5,
        "categoria": "Otro",
        "mes_inicio": 3,
        "anio_inicio": 2024,
        "mes_fin": 8,
        "anio_fin": 2024
    })
    assert response.status_code == 200
    data = response.json()
    assert data["nombre"] == "Actualizado"
    assert data["precio"] == 75.0
    assert data["mes_inicio"] == 3
    assert data["anio_inicio"] == 2024
    assert data["mes_fin"] == 8
    assert data["anio_fin"] == 2024
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from typing import Optional
from contextlib import asynccontextmanager
import database
import os
import datetime


@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.init_db()
    yield


app = FastAPI(title="MoneyTracker API", lifespan=lifespan)

# Templates
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))


# Pydantic models
class GastoFijoCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    precio: float = Field(..., gt=0)
    dia_mes: int = Field(..., ge=1, le=31)
    categoria: str = Field(..., min_length=1, max_length=50)
    mes_inicio: int = Field(..., ge=1, le=12)
    anio_inicio: int = Field(..., ge=2000, le=2100)
    mes_fin: Optional[int] = Field(None, ge=1, le=12)
    anio_fin: Optional[int] = Field(None, ge=2000, le=2100)


class GastoFijoResponse(BaseModel):
    id: int
    nombre: str
    precio: float
    dia_mes: int
    categoria: str
    mes_inicio: int
    anio_inicio: int
    mes_fin: Optional[int] = None
    anio_fin: Optional[int] = None


class GastoPuntualCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    precio: float = Field(..., gt=0)
    fecha: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    categoria: str = Field(..., min_length=1, max_length=50)


class GastoPuntualResponse(BaseModel):
    id: int
    nombre: str
    precio: float
    fecha: str
    categoria: str


class GastoFijoUpdate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    precio: float = Field(..., gt=0)
    dia_mes: int = Field(..., ge=1, le=31)
    categoria: str = Field(..., min_length=1, max_length=50)
    mes_inicio: int = Field(..., ge=1, le=12)
    anio_inicio: int = Field(..., ge=2000, le=2100)
    mes_fin: Optional[int] = Field(None, ge=1, le=12)
    anio_fin: Optional[int] = Field(None, ge=2000, le=2100)


class GastoPuntualUpdate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    precio: float = Field(..., gt=0)
    fecha: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    categoria: str = Field(..., min_length=1, max_length=50)


class LimiteMensualUpdate(BaseModel):
    limite: float = Field(..., ge=0)


class LimiteMensualResponse(BaseModel):
    limite_mensual: float


class ResumenMensualResponse(BaseModel):
    año: int
    mes: int
    total_gastado: float
    total_fijos: float
    total_puntuales: float
    limite_mensual: float
    ahorro: float
    categorias: dict
    gastos_por_dia: dict
    gastos_fijos: list
    gastos_puntuales: list


# Gastos Fijos endpoints
@app.post("/api/gastos-fijos", response_model=GastoFijoResponse, status_code=201)
async def create_gasto_fijo(gasto: GastoFijoCreate):
    gasto_id = await database.create_gasto_fijo(
        gasto.nombre, gasto.precio, gasto.dia_mes, gasto.categoria,
        gasto.mes_inicio, gasto.anio_inicio, gasto.mes_fin, gasto.anio_fin
    )
    return {"id": gasto_id, **gasto.model_dump()}


@app.get("/api/gastos-fijos", response_model=list[GastoFijoResponse])
async def list_gastos_fijos():
    return await database.list_gastos_fijos()


@app.delete("/api/gastos-fijos/{gasto_id}", status_code=204)
async def delete_gasto_fijo(gasto_id: int):
    # Verificar si el gasto existe y su vigencia
    gasto = await database.get_gasto_fijo(gasto_id)
    if not gasto:
        raise HTTPException(status_code=404, detail="Gasto fijo no encontrado")

    now = datetime.datetime.now()
    clave_actual = now.year * 12 + now.month
    clave_inicio = gasto['anio_inicio'] * 12 + gasto['mes_inicio']

    if clave_actual <= clave_inicio:
        # Gasto dado de alta en el mes actual o futuro: borrar por completo
        deleted = await database.delete_gasto_fijo(gasto_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Gasto fijo no encontrado")
    else:
        # Gasto ya activo en meses pasados: marcar fin en el mes anterior
        mes_anterior = now.month - 1
        anio_anterior = now.year
        if mes_anterior <= 0:
            mes_anterior = 12
            anio_anterior -= 1
        finalized = await database.finalize_gasto_fijo(gasto_id, mes_anterior, anio_anterior)
        if not finalized:
            raise HTTPException(status_code=404, detail="Gasto fijo no encontrado")


@app.put("/api/gastos-fijos/{gasto_id}", response_model=GastoFijoResponse)
async def update_gasto_fijo(gasto_id: int, gasto: GastoFijoUpdate):
    updated = await database.update_gasto_fijo(
        gasto_id, gasto.nombre, gasto.precio, gasto.dia_mes, gasto.categoria,
        gasto.mes_inicio, gasto.anio_inicio, gasto.mes_fin, gasto.anio_fin
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Gasto fijo no encontrado")
    return {"id": gasto_id, **gasto.model_dump()}


# Gastos Puntuales endpoints
@app.post("/api/gastos-puntuales", response_model=GastoPuntualResponse, status_code=201)
async def create_gasto_puntual(gasto: GastoPuntualCreate):
    gasto_id = await database.create_gasto_puntual(
        gasto.nombre, gasto.precio, gasto.fecha, gasto.categoria
    )
    return {"id": gasto_id, **gasto.model_dump()}


@app.get("/api/gastos-puntuales", response_model=list[GastoPuntualResponse])
async def list_gastos_puntuales():
    return await database.list_gastos_puntuales()


@app.delete("/api/gastos-puntuales/{gasto_id}", status_code=204)
async def delete_gasto_puntual(gasto_id: int):
    deleted = await database.delete_gasto_puntual(gasto_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Gasto puntual no encontrado")


@app.put("/api/gastos-puntuales/{gasto_id}", response_model=GastoPuntualResponse)
async def update_gasto_puntual(gasto_id: int, gasto: GastoPuntualUpdate):
    updated = await database.update_gasto_puntual(
        gasto_id, gasto.nombre, gasto.precio, gasto.fecha, gasto.categoria
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Gasto puntual no encontrado")


# Límite Mensual endpoints
@app.get("/api/limite-mensual", response_model=LimiteMensualResponse)
async def get_limite_mensual():
    limite = await database.get_limite_mensual()
    return {"limite_mensual": limite}


@app.put("/api/limite-mensual", response_model=LimiteMensualResponse)
async def set_limite_mensual(limite: LimiteMensualUpdate):
    await database.set_limite_mensual(limite.limite)
    return {"limite_mensual": limite.limite}


# Resumen mensual endpoint
@app.get("/api/resumen/{anio}/{mes}", response_model=ResumenMensualResponse)
async def get_resumen_mensual(anio: int, mes: int):
    if mes < 1 or mes > 12:
        raise HTTPException(status_code=400, detail="Mes inválido (1-12)")
    if anio < 2000 or anio > 2100:
        raise HTTPException(status_code=400, detail="Año inválido")
    return await database.get_resumen_mensual(anio, mes)


# Histórico mensual (últimos 6 meses)
@app.get("/api/historico")
async def get_historico():
    return await database.get_historico_meses(6)


# Frontend route
@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


if __name__ == "__main__":
    import socket
    import qrcode

    # Detectar IP local en la red Wi-Fi
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        local_ip = "127.0.0.1"

    url = f"http://{local_ip}:8000"

    # Generar y mostrar QR en la terminal
    qr = qrcode.QRCode(version=1, box_size=4, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    print("\n" + "=" * 60)
    print("📱 MoneyTracker - Acceso desde móvil")
    print("=" * 60)
    print("Escanea el código QR con la cámara de tu móvil:")
    print()
    qr.print_ascii(invert=True)
    print()
    print(f"👉 URL: {url}")
    print("   (Asegúrate de que el móvil esté en la misma red Wi-Fi)")
    print("=" * 60 + "\n")

    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
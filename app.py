import os
from datetime import date, datetime

import httpx
from dotenv import load_dotenv
from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import db
from llm_chat import generate_trade_analysis

load_dotenv()
db.init_db()

API_KEY = os.getenv("EXTERNAL_API_KEY")
BASE_URL = os.getenv("BASE_URL")

if not API_KEY:
    raise RuntimeError("Api key mangler i miljøvariabler")
if not BASE_URL:
    raise RuntimeError("URL mangler i miljøvariabler")

app = FastAPI()

WANTED_FIELDS = [
    "registration_number",
    "status",
    "status_date",
    "vin",
    "total_weight",
    "seats",
    "doors",
    "variant",
    "model_year",
    "color",
    "fuel_type",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],  # Streamlit
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def capitalize_text(value: str) -> str:
    if not value:
        return ""
    return " ".join(part[:1].upper() + part[1:].lower() for part in value.split())


def format_syn(mot_info_obj) -> str:
    if not isinstance(mot_info_obj, dict):
        return ""

    raw_syn_date = str(mot_info_obj.get("date", "") or "")
    result_status = str(mot_info_obj.get("result", "") or "")

    try:
        syn_date = date.fromisoformat(raw_syn_date)
        formatted_syn_date = syn_date.strftime("%d.%m.%Y")
    except Exception:
        try:
            syn_dt = datetime.fromisoformat(raw_syn_date.replace("Z", "+00:00"))
            formatted_syn_date = syn_dt.strftime("%d.%m.%Y")
        except Exception:
            formatted_syn_date = raw_syn_date

    if result_status.lower() != "godkendt" and formatted_syn_date:
        formatted_syn_date += " omsyn"

    return formatted_syn_date


def parse_model_year(first_registration: str | None, fallback_model_year):
    if not first_registration:
        return fallback_model_year

    raw_date = str(first_registration)
    date_without_timezone = raw_date.split("+")[0]

    try:
        parsed_date = date.fromisoformat(date_without_timezone)
        return parsed_date.year
    except Exception:
        try:
            parsed_dt = datetime.fromisoformat(date_without_timezone.replace("Z", ""))
            return parsed_dt.year
        except Exception:
            return fallback_model_year


def map_vehicle_data(data: dict) -> dict:
    make = capitalize_text(str(data.get("make", "") or ""))
    model = capitalize_text(str(data.get("model", "") or ""))
    model_display = f"{make} {model}".strip()

    mapped = {field: data.get(field) for field in WANTED_FIELDS}
    mapped["model_year"] = parse_model_year(
        data.get("first_registration") or "",
        data.get("model_year"),
    )
    mapped["make"] = make
    mapped["model"] = model
    mapped["model_display"] = model_display
    mapped["syn"] = format_syn(data.get("mot_info"))
    return mapped


class AnalyseRequest(BaseModel):
    bought_cars: list[dict] = []
    sold_cars: list[dict] = []
    stock_cars: list[dict] = []
    stats: dict = {}


# --- Cars CRUD endpoints ---


@app.get("/api/cars/{table}")
def get_cars(table: str):
    allowed = {"bought_cars", "sold_cars", "stock_cars"}
    if table not in allowed:
        raise HTTPException(status_code=400, detail="Ugyldig tabel")
    return db.load_table(table)


@app.post("/api/cars/buy")
def buy_car(car: dict = Body(...)):
    bought_id = db.insert_row("bought_cars", car)
    stock_id = db.insert_row("stock_cars", car)
    return {"bought_id": bought_id, "stock_id": stock_id}


@app.post("/api/cars/sell-direct")
def sell_direct(car: dict = Body(...)):
    sold_id = db.insert_row("sold_cars", car)
    return {"sold_id": sold_id}


@app.post("/api/cars/sell-from-stock/{stock_db_id}")
def sell_from_stock(stock_db_id: int, car: dict = Body(...)):
    sold_id = db.insert_row("sold_cars", car)
    db.delete_row("stock_cars", stock_db_id)
    return {"sold_id": sold_id}


@app.post("/api/ai/analyse")
async def ai_analyse(payload: AnalyseRequest):
    if not payload.bought_cars and not payload.sold_cars:
        raise HTTPException(status_code=400, detail="Ingen handelsdata at analysere")
    try:
        analyse = await generate_trade_analysis(
            payload.bought_cars,
            payload.sold_cars,
            payload.stock_cars,
            payload.stats,
        )
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception:
        raise HTTPException(status_code=502, detail="Fejl ved kald til AI-tjeneste")
    return {"analyse": analyse}


@app.get("/api/bil/{nummerplade}")
async def hent_bil_data(nummerplade: str):
    ekstern_url = f"{BASE_URL}/vehicles/{nummerplade}"

    headers: dict[str, str] = {"X-AUTH-TOKEN": API_KEY or ""}
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(ekstern_url, headers=headers)
            r.raise_for_status()
            data = r.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail="Ekstern API fejl")
    except httpx.RequestError:
        raise HTTPException(status_code=502, detail="Kunne ikke kontakte ekstern API")

    return map_vehicle_data(data)

import os
from functools import lru_cache

import argostranslate.translate
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

MAX_CHARS = int(os.getenv("MAX_CHARS", "5000"))

app = FastAPI(title="razemcontent-translator-service", version="1.0.0")

# CORS: permite que la app llame a este servicio.
# "*" sirve para probar; antes de publicar, cambia por la direccion real de tu app.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class TranslateRequest(BaseModel):
    text: str | list[str] = Field(..., description="Texto o lista de textos")
    source: str = Field(..., examples=["es"])
    target: str = Field(..., examples=["en"])


class TranslateResponse(BaseModel):
    source: str
    target: str
    translated: str | list[str]


@lru_cache(maxsize=64)
def _get_translation(source: str, target: str):
    langs = {l.code: l for l in argostranslate.translate.get_installed_languages()}
    if source not in langs or target not in langs:
        return None
    return langs[source].get_translation(langs[target])


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/languages")
def languages():
    langs = argostranslate.translate.get_installed_languages()
    return [
        {
            "code": l.code,
            "name": l.name,
            "targets": [t.to_lang.code for t in l.translations_from],
        }
        for l in langs
    ]


@app.post("/translate", response_model=TranslateResponse)
def translate(req: TranslateRequest):
    if req.source == req.target:
        return TranslateResponse(source=req.source, target=req.target, translated=req.text)

    texts = req.text if isinstance(req.text, list) else [req.text]
    if any(len(t) > MAX_CHARS for t in texts):
        raise HTTPException(413, f"Cada texto debe tener como máximo {MAX_CHARS} caracteres")

    translation = _get_translation(req.source, req.target)
    if translation is None:
        raise HTTPException(
            400, f"Par de idiomas no instalado: {req.source} -> {req.target}. Consulta /languages"
        )

    out = [translation.translate(t) if t.strip() else t for t in texts]
    return TranslateResponse(
        source=req.source,
        target=req.target,
        translated=out if isinstance(req.text, list) else out[0],
    )
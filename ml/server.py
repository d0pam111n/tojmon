#!/usr/bin/env python3
"""
Localhost-only FastAPI server for Tojmon using the full fine-tuned google/gemma-3-270m
model (ml/outputs/gemma3-270m-full).

- Strictly binds to 127.0.0.1:8000 (Caddy handles HTTPS on d0pam1n.runs-on.dev).
- Keeps the model permanently loaded in VRAM and warms up CUDA kernels on startup.
- Supports text conversion (POST /convert) and layout-preserving document conversion
  (POST /convert-file for .docx, .pptx, .pdf, .txt) with NO rate-limit on files.
- Persistent IP banlist (ml/banned_ips.json): any external IP requesting .env, .git,
  config, graphql, php, or any endpoint not covered by frontend/backend/APK is
  immediately banned permanently with 403 Forbidden.
"""

from __future__ import annotations

import ipaddress
import json
import logging
import os
import re
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import quote

# Use local HF cache by default to avoid slow online publisher-trust checks on startup
os.environ.setdefault("HF_HUB_OFFLINE", "1")
logging.getLogger("kernels._internals.hf_hub").setLevel(logging.ERROR)

import torch
import uvicorn
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field
from transformers import AutoModelForCausalLM, AutoTokenizer

from doc_converter import (
    convert_docx_bytes,
    convert_pdf_bytes,
    convert_pptx_bytes,
    convert_txt_bytes,
)

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = os.environ.get("TOJMON_MODEL_DIR", str(BASE_DIR / "outputs" / "gemma3-270m-full"))
MODEL_LABEL = "google/gemma-3-270m + tojmon"
SEP = "\n=>\n"
MAX_CHUNK_CHARS = 260
HOST = "127.0.0.1"
PORT = int(os.environ.get("TOJMON_PORT", "8000"))
MAX_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MB (no rate limit on files)
BANNED_FILE = Path(__file__).with_name("banned_ips.json")

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+")

state: dict[str, Any] = {
    "tokenizer": None,
    "model": None,
    "model_label": MODEL_LABEL,
    "load_seconds": None,
    "warmed_up": False,
}
gen_lock = threading.Lock()
ban_lock = threading.Lock()


def load_banned_ips() -> dict[str, dict[str, str]]:
    if not BANNED_FILE.exists():
        return {}
    try:
        data = json.loads(BANNED_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


banned_ips: dict[str, dict[str, str]] = load_banned_ips()


def save_banned_ips() -> None:
    try:
        BANNED_FILE.write_text(
            json.dumps(banned_ips, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except Exception as exc:
        print(f"[tojmon] Failed to save banned_ips.json: {exc}")


def get_client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for", "")
    if xff:
        # First IP is original client set/appended by Caddy
        candidate = xff.split(",")[0].strip()
        if candidate:
            return candidate
    real_ip = request.headers.get("x-real-ip", "").strip()
    if real_ip:
        return real_ip
    return request.client.host if request.client else "unknown"


def is_protected_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
        return ip.is_loopback or ip in ipaddress.ip_network("192.168.0.0/16")
    except ValueError:
        return True


def ban_ip(ip_str: str, reason: str) -> bool:
    if not ip_str or is_protected_ip(ip_str):
        return False
    with ban_lock:
        if ip_str in banned_ips:
            return False
        banned_ips[ip_str] = {
            "reason": reason[:200],
            "banned_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        save_banned_ips()
    print(f"[BAN] {ip_str} -> {reason}")
    return True


def split_into_chunks(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Keep paragraphs inside Gemma's trained length window without breaking words."""
    if len(text) <= max_chars:
        return [text]

    sentences = SENTENCE_SPLIT_RE.split(text)
    chunks: list[str] = []
    cur = ""
    for sent in sentences:
        if not sent:
            continue
        if len(sent) > max_chars:
            if cur:
                chunks.append(cur)
                cur = ""
            # Fallback: split oversized sentence by words
            word_buf = ""
            for word in sent.split():
                cand = f"{word_buf} {word}" if word_buf else word
                if len(cand) <= max_chars:
                    word_buf = cand
                else:
                    if word_buf:
                        chunks.append(word_buf)
                    word_buf = word
            if word_buf:
                chunks.append(word_buf)
        elif not cur:
            cur = sent
        elif len(cur) + 1 + len(sent) <= max_chars:
            cur = f"{cur} {sent}"
        else:
            chunks.append(cur)
            cur = sent
    if cur:
        chunks.append(cur)
    return chunks or [text]


def generate_chunk(text: str) -> str:
    tokenizer = state["tokenizer"]
    model = state["model"]
    if tokenizer is None or model is None:
        raise RuntimeError("Model is not loaded")

    clean = text.strip()
    if not clean or not any(ch.isalpha() for ch in clean):
        return text

    parts = split_into_chunks(clean)
    out_parts: list[str] = []
    for part in parts:
        prompt = f"{part}{SEP}"
        inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
        in_len = inputs["input_ids"].shape[1]
        max_new_tokens = min(384, max(48, int(len(part) * 0.9) + 32))

        with torch.inference_mode():
            output_ids = model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id,
                eos_token_id=tokenizer.eos_token_id,
            )

        pred = tokenizer.decode(output_ids[0][in_len:], skip_special_tokens=True).strip()
        if SEP.strip() in pred:
            pred = pred.split(SEP.strip())[0].strip()
        out_parts.append(pred)

    lead = text[: len(text) - len(text.lstrip())]
    trail = text[len(text.rstrip()) :]
    return f"{lead}{' '.join(out_parts)}{trail}"


def load_model() -> None:
    t0 = time.perf_counter()
    if not os.path.isdir(MODEL_DIR):
        raise RuntimeError(f"Model directory not found: {MODEL_DIR}")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if device == "cuda" else torch.float32

    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_DIR,
        dtype=dtype,
        attn_implementation="eager",
        local_files_only=True,
    ).to(device)
    if hasattr(model, "generation_config"):
        model.generation_config.max_length = None

    model.eval()
    state["tokenizer"] = tokenizer
    state["model"] = model
    state["model_label"] = MODEL_LABEL

    # Warm up CUDA kernels at startup so the first user request has NO cold start
    try:
        _ = generate_chunk("Салом, дустам! Имруз ба шахр меравем.")
        state["warmed_up"] = True
    except Exception as exc:
        print(f"[tojmon] Warmup warning: {exc}")

    state["load_seconds"] = round(time.perf_counter() - t0, 2)
    print(f"[tojmon] Loaded & warmed up {MODEL_LABEL} ({device}) in {state['load_seconds']}s (banned IPs: {len(banned_ips)})")


def convert_long_text(text: str) -> str:
    paragraphs = text.split("\n")
    out: list[str] = []
    with gen_lock:
        for p in paragraphs:
            if not p.strip():
                out.append(p)
                continue
            lead = p[: len(p) - len(p.lstrip())]
            trail = p[len(p.rstrip()) :]
            out.append(f"{lead}{generate_chunk(p.strip())}{trail}")
    return "\n".join(out)


def convert_short_locked(text: str) -> str:
    with gen_lock:
        return generate_chunk(text)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    load_model()
    yield


app = FastAPI(title="Tojmon", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "https://d0pam1n.runs-on.dev",
        "http://d0pam1n.runs-on.dev",
    ],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

ALLOWED_PATHS = {"/health", "/convert", "/convert-file", "/security/trap", "/security/check"}


@app.middleware("http")
async def ban_enforcement_middleware(request: Request, call_next):
    ip = get_client_ip(request)
    if ip in banned_ips:
        return JSONResponse(status_code=403, content={"detail": "Forbidden"})

    path = request.url.path
    # Any request hitting an unexposed backend endpoint automatically bans the sender IP
    if request.method != "OPTIONS" and path not in ALLOWED_PATHS:
        ban_ip(ip, f"unknown endpoint {request.method} {path}")
        return JSONResponse(status_code=403, content={"detail": "Forbidden"})

    return await call_next(request)


@app.api_route("/security/trap", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"])
async def security_trap(request: Request, path: str = "trap") -> JSONResponse:
    ip = get_client_ip(request)
    ban_ip(ip, f"trap {request.method} {path}")
    return JSONResponse(status_code=403, content={"detail": "Forbidden"})


@app.get("/security/check")
async def security_check(request: Request) -> Response:
    ip = get_client_ip(request)
    if ip in banned_ips:
        return Response(status_code=403)
    return Response(status_code=200)


class ConvertRequest(BaseModel):
    text: str = Field(..., max_length=20000)


class ConvertResponse(BaseModel):
    result: str
    model: str
    elapsed_ms: int


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok" if state["model"] is not None else "loading",
        "model": state.get("model_label", MODEL_LABEL),
        "load_seconds": state["load_seconds"],
        "warmed_up": state["warmed_up"],
        "cuda_available": torch.cuda.is_available(),
    }


@app.post("/convert", response_model=ConvertResponse)
def convert(req: ConvertRequest) -> ConvertResponse:
    if state["model"] is None:
        raise HTTPException(status_code=503, detail="Model is still loading")
    if not req.text.strip():
        return ConvertResponse(result=req.text, model=state.get("model_label", MODEL_LABEL), elapsed_ms=0)

    t0 = time.perf_counter()
    try:
        result = convert_long_text(req.text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    return ConvertResponse(result=result, model=state.get("model_label", MODEL_LABEL), elapsed_ms=elapsed_ms)


MIME_MAP = {
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".pdf": "application/pdf",
    ".txt": "text/plain; charset=utf-8",
}


@app.post("/convert-file")
async def convert_file(file: UploadFile = File(...)) -> Response:
    if state["model"] is None:
        raise HTTPException(status_code=503, detail="Model is still loading")

    orig_name = file.filename or "document.txt"
    ext = Path(orig_name).suffix.lower()
    if ext not in MIME_MAP:
        raise HTTPException(
            status_code=400,
            detail=f"Формат {ext or '?'} не поддерживается. Допустимо: .docx, .pptx, .pdf, .txt",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Пустой файл")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Файл слишком большой")

    try:
        if ext == ".docx":
            result_bytes = convert_docx_bytes(data, convert_short_locked)
        elif ext == ".pptx":
            result_bytes = convert_pptx_bytes(data, convert_short_locked)
        elif ext == ".pdf":
            result_bytes = convert_pdf_bytes(data, convert_short_locked)
        else:
            result_bytes = convert_txt_bytes(data, convert_short_locked)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ошибка обработки файла: {exc}") from exc

    out_name = f"tojmon_{Path(orig_name).name}"
    ascii_fallback = f"tojmon_document{ext}"
    encoded_name = quote(out_name)
    return Response(
        content=result_bytes,
        media_type=MIME_MAP[ext],
        headers={
            "Content-Disposition": f'attachment; filename="{ascii_fallback}"; filename*=UTF-8\'\'{encoded_name}',
            "X-Tojmon-Filename": encoded_name,
        },
    )


if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT, log_level="info")

from __future__ import annotations
import json, os, secrets
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Text, select, delete
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./studio.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

API_KEY = os.getenv("STUDIO_API_KEY", "")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "*").split(",") if x.strip()]

engine_args = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    engine_args["connect_args"] = {"check_same_thread": False}
engine = create_engine(DATABASE_URL, **engine_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase): pass

class Project(Base):
    __tablename__ = "projects"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    format: Mapped[str] = mapped_column(String(80))
    duration: Mapped[str] = mapped_column(String(40))
    visual_style: Mapped[str] = mapped_column(String(120))
    notes: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(80), default="Naskah & storyboard")
    created_at: Mapped[str] = mapped_column(String(40))
    updated_at: Mapped[str] = mapped_column(String(40))

class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(40), index=True)
    tool_id: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(40), default="queued")
    input_json: Mapped[str] = mapped_column(Text, default="{}")
    output_json: Mapped[str] = mapped_column(Text, default="{}")
    message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[str] = mapped_column(String(40))
    updated_at: Mapped[str] = mapped_column(String(40))

Base.metadata.create_all(engine)

app = FastAPI(title="AI VIDEO STUDIO API", version="2.1.0",
              description="Backend pengelola proyek dan antrean AI VIDEO STUDIO.")
app.add_middleware(CORSMiddleware,
    allow_origins=["*"] if origins == ["*"] else origins,
    allow_credentials=False, allow_methods=["GET","POST","PATCH","DELETE","OPTIONS"],
    allow_headers=["Content-Type","X-API-Key"])

TOOLS = [
 {"id":"auto_clipping","name":"Auto Clipping","repo":"https://github.com/artbyjazi/autoclip","status":"planned","note":"Aplikasi local-first; perlu uji deployment Linux dan adapter."},
 {"id":"auto_edit","name":"Auto Edit","repo":"https://github.com/WyattBlue/auto-editor","status":"planned","note":"CLI untuk pemotongan/edit otomatis; perlu FFmpeg dan worker."},
 {"id":"moneyprinterturbo","name":"MoneyPrinterTurbo","repo":"https://github.com/harry0703/MoneyPrinterTurbo","status":"planned","note":"Memiliki API dan Docker; beberapa provider memerlukan API key."},
 {"id":"dubbing_lipsync","name":"Dubbing + Lip Sync (MuseTalk)","repo":"https://github.com/TMElyralab/MuseTalk","status":"gpu_required","note":"Perlu environment GPU untuk inference; periksa lisensi semua model pihak ketiga."},
 {"id":"robust_video_matting","name":"RobustVideoMatting","repo":"https://github.com/PeterL1n/RobustVideoMatting","status":"planned","note":"GPL-3.0; cek kewajiban lisensi bila mendistribusikan/mengubah software."},
 {"id":"wan22","name":"Wan 2.2","repo":"https://github.com/Wan-Video/Wan2.2","status":"deferred","note":"Ditunda sesuai pilihan; model TI2V-5B butuh sekitar 24 GB VRAM menurut README resmi."},
]

def auth(x_api_key: str | None = Header(default=None)):
    if not API_KEY:
        raise HTTPException(503, "STUDIO_API_KEY belum diatur pada server.")
    if not x_api_key or not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(401, "API key tidak valid.")

def stamp(): return datetime.now(timezone.utc).isoformat()
def project_dict(p):
    return {k:getattr(p,k) for k in ("id","title","format","duration","visual_style","notes","status","created_at","updated_at")}

class ProjectIn(BaseModel):
    title: str = Field(min_length=1,max_length=200)
    format: str = "YouTube Shorts 9:16"
    duration: str = "45–60 detik"
    visual_style: str = "Animasi ilustrasi sinematik"
    notes: str = ""
class ProjectPatch(BaseModel):
    status: str | None = None
    notes: str | None = None
class JobIn(BaseModel):
    project_id: str
    tool_id: str
    parameters: dict[str,Any] = {}

@app.get("/")
def root(): return {"name":"AI VIDEO STUDIO API","version":"2.1.0","docs":"/docs"}
@app.get("/health")
def health(): return {"ok":True,"service":"ai-video-studio-api","time":stamp()}
@app.get("/api/tools", dependencies=[Depends(auth)])
def tools(): return {"tools":TOOLS}
@app.get("/api/projects", dependencies=[Depends(auth)])
def list_projects():
    with SessionLocal() as s:
        return {"projects":[project_dict(p) for p in s.scalars(select(Project).order_by(Project.created_at.desc())).all()]}
@app.post("/api/projects",status_code=201,dependencies=[Depends(auth)])
def create_project(data:ProjectIn):
    now=stamp(); p=Project(id=secrets.token_urlsafe(10),title=data.title.strip(),format=data.format,
      duration=data.duration,visual_style=data.visual_style,notes=data.notes,
      status="Naskah & storyboard",created_at=now,updated_at=now)
    with SessionLocal() as s:
        s.add(p); s.commit(); s.refresh(p); return {"project":project_dict(p)}
@app.patch("/api/projects/{pid}",dependencies=[Depends(auth)])
def patch_project(pid:str,data:ProjectPatch):
    changes=data.model_dump(exclude_unset=True)
    if not changes: raise HTTPException(400,"Tidak ada perubahan.")
    with SessionLocal() as s:
        p=s.get(Project,pid)
        if not p: raise HTTPException(404,"Proyek tidak ditemukan.")
        for k,v in changes.items(): setattr(p,k,v)
        p.updated_at=stamp(); s.commit(); s.refresh(p)
        return {"project":project_dict(p)}
@app.delete("/api/projects/{pid}",dependencies=[Depends(auth)])
def remove_project(pid:str):
    with SessionLocal() as s:
        p=s.get(Project,pid)
        if not p: raise HTTPException(404,"Proyek tidak ditemukan.")
        s.execute(delete(Job).where(Job.project_id==pid)); s.delete(p); s.commit()
    return {"deleted":True}
@app.post("/api/jobs",status_code=202,dependencies=[Depends(auth)])
def submit_job(data:JobIn):
    tool=next((t for t in TOOLS if t["id"]==data.tool_id),None)
    if not tool: raise HTTPException(404,"Tool tidak dikenal.")
    if tool["status"]!="connected":
        raise HTTPException(503,detail=f'{tool["name"]} belum terhubung. Status: {tool["status"]}.')
    with SessionLocal() as s:
        if not s.get(Project,data.project_id): raise HTTPException(404,"Proyek tidak ditemukan.")
        now=stamp(); j=Job(id=secrets.token_urlsafe(12),project_id=data.project_id,tool_id=data.tool_id,
          status="queued",input_json=json.dumps(data.parameters,ensure_ascii=False),output_json="{}",
          message="Masuk antrean; worker belum dipasang.",created_at=now,updated_at=now)
        s.add(j); s.commit()
        return {"job_id":j.id,"status":j.status}
@app.get("/api/jobs",dependencies=[Depends(auth)])
def jobs():
    with SessionLocal() as s:
        rows=s.scalars(select(Job).order_by(Job.created_at.desc())).all()
        return {"jobs":[{k:getattr(j,k) for k in ("id","project_id","tool_id","status","input_json","output_json","message","created_at","updated_at")} for j in rows]}

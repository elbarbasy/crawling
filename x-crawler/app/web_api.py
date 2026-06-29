"""
X Crawler Web API - FastAPI Backend
Menyediakan REST API dan Web UI untuk manajemen crawler
"""
import os
import sys
import json
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import Config
from app.database import DatabaseManager
from app.crawler import XCrawler
from app.exporter import DataExporter
from app.logger import setup_logger

logger = setup_logger("web_api")

# Global state
crawler_instance: Optional[XCrawler] = None
crawler_task: Optional[asyncio.Task] = None
is_running = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle management untuk aplikasi FastAPI"""
    # Startup
    global crawler_instance
    config = Config()
    db_manager = DatabaseManager(config.database_path)
    await db_manager.initialize()
    
    crawler_instance = XCrawler(config, db_manager)
    
    logger.info("Web API started successfully")
    yield
    
    # Shutdown
    global is_running
    is_running = False
    if crawler_task and not crawler_task.done():
        crawler_task.cancel()
        try:
            await crawler_task
        except asyncio.CancelledError:
            pass
    logger.info("Web API shutdown complete")


app = FastAPI(
    title="X Crawler API",
    description="API dan Dashboard untuk X (Twitter) Crawler - Analisis Sentimen WFH ASN",
    version="1.0.0",
    lifespan=lifespan
)

# Setup templates dan static files
BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Models
class QueryModel(BaseModel):
    query: str
    is_active: bool = True


class CrawlerConfig(BaseModel):
    queries: Optional[List[str]] = None
    scroll_limit: Optional[int] = 10
    interval: Optional[int] = 15


# Routes
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Halaman dashboard utama"""
    stats = await get_statistics()
    queries = await get_queries()
    
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "stats": stats,
        "queries": queries,
        "is_running": is_running
    })


@app.get("/api/stats")
async def get_statistics():
    """Endpoint untuk mendapatkan statistik crawler"""
    try:
        config = Config()
        db_manager = DatabaseManager(config.database_path)
        
        total_tweets = await db_manager.get_total_count()
        today_tweets = await db_manager.get_today_count()
        
        # Hitung tweet per menit (estimasi dari 1 jam terakhir)
        recent_tweets = await db_manager.get_recent_count(minutes=60)
        tweets_per_minute = recent_tweets / 60.0 if recent_tweets > 0 else 0
        
        # Ukuran database
        db_size = os.path.getsize(config.database_path) / (1024 * 1024)  # MB
        
        # Runtime
        runtime = "0:00:00"
        if is_running and crawler_instance:
            elapsed = datetime.now() - crawler_instance.start_time if hasattr(crawler_instance, 'start_time') else datetime.now()
            runtime = str(elapsed).split('.')[0]
        
        return {
            "total_tweets": total_tweets,
            "today_tweets": today_tweets,
            "tweets_per_minute": round(tweets_per_minute, 2),
            "database_size_mb": round(db_size, 2),
            "runtime": runtime,
            "status": "running" if is_running else "stopped",
            "error_count": 0  # Bisa ditambahkan tracking error
        }
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        return {
            "total_tweets": 0,
            "today_tweets": 0,
            "tweets_per_minute": 0,
            "database_size_mb": 0,
            "runtime": "0:00:00",
            "status": "error",
            "error_count": 0
        }


@app.get("/api/queries")
async def get_queries():
    """Endpoint untuk mendapatkan daftar query"""
    try:
        config = Config()
        return {"queries": config.queries, "count": len(config.queries)}
    except Exception as e:
        logger.error(f"Error getting queries: {e}")
        return {"queries": [], "count": 0}


@app.post("/api/queries/add")
async def add_query(query: QueryModel):
    """Endpoint untuk menambah query baru"""
    try:
        config = Config()
        
        # Baca queries existing
        queries_file = Path(config.session_dir) / "custom_queries.json"
        
        if queries_file.exists():
            with open(queries_file, 'r') as f:
                custom_queries = json.load(f)
        else:
            custom_queries = []
        
        # Tambah query baru jika belum ada
        if query.query not in custom_queries:
            custom_queries.append({
                "query": query.query,
                "is_active": query.is_active,
                "added_at": datetime.now().isoformat()
            })
            
            with open(queries_file, 'w') as f:
                json.dump(custom_queries, f, indent=2)
            
            logger.info(f"Query added: {query.query}")
            return {"success": True, "message": "Query berhasil ditambahkan"}
        else:
            return {"success": False, "message": "Query sudah ada"}
            
    except Exception as e:
        logger.error(f"Error adding query: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/queries/{query_index}")
async def delete_query(query_index: int):
    """Endpoint untuk menghapus query"""
    try:
        config = Config()
        queries_file = Path(config.session_dir) / "custom_queries.json"
        
        if queries_file.exists():
            with open(queries_file, 'r') as f:
                custom_queries = json.load(f)
            
            if 0 <= query_index < len(custom_queries):
                deleted = custom_queries.pop(query_index)
                
                with open(queries_file, 'w') as f:
                    json.dump(custom_queries, f, indent=2)
                
                logger.info(f"Query deleted: {deleted['query']}")
                return {"success": True, "message": "Query berhasil dihapus"}
        
        raise HTTPException(status_code=404, detail="Query tidak ditemukan")
        
    except Exception as e:
        logger.error(f"Error deleting query: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/session/upload")
async def upload_session(file: UploadFile = File(...)):
    """Endpoint untuk upload file session cookies"""
    try:
        config = Config()
        session_file = Path(config.session_dir) / "cookies.json"
        
        # Validasi file
        if not file.filename.endswith('.json'):
            raise HTTPException(status_code=400, detail="File harus berformat JSON")
        
        # Baca dan validasi konten
        content = await file.read()
        cookies_data = json.loads(content)
        
        if not isinstance(cookies_data, list):
            raise HTTPException(status_code=400, detail="Format cookies tidak valid")
        
        # Simpan file
        with open(session_file, 'wb') as f:
            f.write(content)
        
        logger.info("Session cookies uploaded successfully")
        return {"success": True, "message": "Session berhasil diupload"}
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="File JSON tidak valid")
    except Exception as e:
        logger.error(f"Error uploading session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/session/status")
async def session_status():
    """Endpoint untuk mengecek status session"""
    try:
        config = Config()
        session_file = Path(config.session_dir) / "cookies.json"
        
        if session_file.exists():
            # Cek apakah session masih valid (bisa diperbaiki dengan validasi lebih lanjut)
            return {
                "has_session": True,
                "session_file": str(session_file),
                "last_modified": datetime.fromtimestamp(session_file.stat().st_mtime).isoformat()
            }
        else:
            return {
                "has_session": False,
                "message": "Belum ada session. Silakan login atau upload cookies."
            }
    except Exception as e:
        logger.error(f"Error checking session status: {e}")
        return {"has_session": False, "error": str(e)}


@app.post("/api/crawler/start")
async def start_crawler(background_tasks: BackgroundTasks):
    """Endpoint untuk memulai crawler"""
    global is_running, crawler_task
    
    if is_running:
        return {"success": False, "message": "Crawler sudah berjalan"}
    
    try:
        config = Config()
        db_manager = DatabaseManager(config.database_path)
        
        # Cek session
        session_file = Path(config.session_dir) / "cookies.json"
        if not session_file.exists():
            return {"success": False, "message": "Session tidak ditemukan. Silakan login atau upload cookies terlebih dahulu."}
        
        # Inisialisasi crawler jika belum
        if crawler_instance is None:
            crawler_instance = XCrawler(config, db_manager)
        
        # Start crawler di background
        async def run_crawler():
            global is_running
            is_running = True
            try:
                await crawler_instance.run()
            except Exception as e:
                logger.error(f"Crawler error: {e}")
            finally:
                is_running = False
        
        crawler_task = asyncio.create_task(run_crawler())
        
        logger.info("Crawler started via API")
        return {"success": True, "message": "Crawler dimulai"}
        
    except Exception as e:
        logger.error(f"Error starting crawler: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/crawler/stop")
async def stop_crawler():
    """Endpoint untuk menghentikan crawler"""
    global is_running
    
    if not is_running:
        return {"success": False, "message": "Crawler tidak sedang berjalan"}
    
    is_running = False
    
    logger.info("Crawler stopped via API")
    return {"success": True, "message": "Crawler dihentikan"}


@app.get("/api/crawler/status")
async def crawler_status():
    """Endpoint untuk mendapatkan status crawler"""
    return {
        "is_running": is_running,
        "status": "running" if is_running else "stopped"
    }


@app.get("/api/export/{format}")
async def export_data(format: str):
    """Endpoint untuk export data"""
    try:
        config = Config()
        db_manager = DatabaseManager(config.database_path)
        exporter = DataExporter(config, db_manager)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format == "csv":
            filename = f"tweets_{timestamp}.csv"
            filepath = await exporter.export_to_csv(filename)
        elif format == "excel":
            filename = f"tweets_{timestamp}.xlsx"
            filepath = await exporter.export_to_excel(filename)
        elif format == "json":
            filename = f"tweets_{timestamp}.json"
            filepath = await exporter.export_to_json(filename)
        else:
            raise HTTPException(status_code=400, detail="Format tidak didukung. Gunakan: csv, excel, json")
        
        # Return file
        return FileResponse(
            path=filepath,
            filename=filename,
            media_type="application/octet-stream"
        )
        
    except Exception as e:
        logger.error(f"Error exporting data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/tweets/recent")
async def get_recent_tweets(limit: int = 50):
    """Endpoint untuk mendapatkan tweet terbaru"""
    try:
        config = Config()
        db_manager = DatabaseManager(config.database_path)
        
        tweets = await db_manager.get_recent_tweets(limit=limit)
        
        return {
            "tweets": tweets,
            "count": len(tweets)
        }
    except Exception as e:
        logger.error(f"Error getting recent tweets: {e}")
        return {"tweets": [], "count": 0}


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "crawler_running": is_running
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

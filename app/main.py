from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
import os
import shutil
from pathlib import Path
from parser.issuer_parsers import parse_file
import json
import csv
from io import StringIO
from storage.gcs_helper import upload_text, download_text, list_bucket_prefix


app = FastAPI(title="Credit Card Statement Parser")
BASE_DIR = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# static and template directories live inside the `app/` folder
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
templates = Jinja2Templates(directory=APP_DIR / "templates")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    dest = UPLOAD_DIR / file.filename
    with open(dest, "wb") as fh:
        shutil.copyfileobj(file.file, fh)
    parsed = parse_file(str(dest))
    # if GCS bucket configured, upload output there; otherwise save locally
    gcs_bucket = os.environ.get('GCS_BUCKET')
    out_name = os.path.splitext(file.filename)[0]
    if gcs_bucket:
        upload_text(gcs_bucket, f"outputs/{out_name}.json", json.dumps(parsed, indent=2))
    else:
        outputs_dir = BASE_DIR / 'outputs'
        outputs_dir.mkdir(parents=True, exist_ok=True)
        out_path = outputs_dir / f"{out_name}.json"
        out_path.write_text(json.dumps(parsed, indent=2), encoding='utf-8')
    return JSONResponse(parsed)


@app.get("/download_csv")
async def download_csv(filename: str):
    # expects outputs/{filename}.json to exist
    out_path = BASE_DIR / 'outputs' / f"{filename}.json"
    if not out_path.exists():
        return JSONResponse({"error": "file not found"}, status_code=404)
    data = json.loads(out_path.read_text(encoding='utf-8'))
    si = StringIO()
    writer = csv.writer(si)
    writer.writerow(['date', 'description', 'amount'])
    for tx in data.get('transactions', []):
        writer.writerow([tx.get('date'), tx.get('description'), tx.get('amount')])
    si.seek(0)
    return StreamingResponse(si, media_type='text/csv', headers={"Content-Disposition": f"attachment; filename=transactions_{filename}.csv"})


@app.get("/outputs_list")
async def outputs_list():
    gcs_bucket = os.environ.get('GCS_BUCKET')
    if gcs_bucket:
        blobs = list_bucket_prefix(gcs_bucket, 'outputs/')
        names = [Path(b).stem for b in blobs if b.endswith('.json')]
        return names
    outputs_dir = BASE_DIR / 'outputs'
    if not outputs_dir.exists():
        return []
    files = [p.stem for p in sorted(outputs_dir.glob('*.json'), key=lambda p: p.stat().st_mtime, reverse=True)]
    return files


@app.get("/outputs/{filename}")
async def get_output(filename: str):
    gcs_bucket = os.environ.get('GCS_BUCKET')
    if gcs_bucket:
        try:
            txt = download_text(gcs_bucket, f'outputs/{filename}')
            return JSONResponse(json.loads(txt))
        except Exception:
            return JSONResponse({'error': 'not found'}, status_code=404)
    out_path = BASE_DIR / 'outputs' / filename
    if not out_path.exists():
        return JSONResponse({'error': 'not found'}, status_code=404)
    return JSONResponse(json.loads(out_path.read_text(encoding='utf-8')))


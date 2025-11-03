from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import mysql.connector
import pytesseract
from PIL import Image
import io

# -----------------------------
# 1️⃣ Inisialisasi Aplikasi
# -----------------------------
app = FastAPI()

# Izinkan akses dari semua origin (untuk front-end)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# 2️⃣ Konfigurasi Tesseract
# -----------------------------
# Pastikan path di bawah sesuai lokasi install tesseract kamu
# (biasanya di "C:\Program Files\Tesseract-OCR\tesseract.exe")
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# -----------------------------
# 3️⃣ Koneksi ke Database MySQL
# -----------------------------
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",       # ganti jika MySQL kamu ada password
        database="ocr_db"  # pastikan database ini sudah kamu buat
    )

# -----------------------------
# 4️⃣ Endpoint: Upload Gambar & Ekstraksi OCR
# -----------------------------
@app.post("/upload_image")
async def upload_image(file: UploadFile = File(...)):
    try:
        # Baca file dari request
        image_bytes = await file.read()
        image = Image.open(io.BytesIO(image_bytes))

        # Jalankan OCR menggunakan pytesseract
        extracted_text = pytesseract.image_to_string(image)

        # Simpan ke database
        db = get_db_connection()
        cursor = db.cursor()
        sql = "INSERT INTO ocr_results (file_name, image_data, extracted_text) VALUES (%s, %s, %s)"
        val = (file.filename, image_bytes, extracted_text)
        cursor.execute(sql, val)
        db.commit()
        cursor.close()
        db.close()

        # Balikkan hasil ke client
        return JSONResponse({
            "status": "success",
            "file_name": file.filename,
            "extracted_text": extracted_text
        })

    except Exception as e:
        return JSONResponse({"status": "error", "message": str(e)})

# -----------------------------
# 5️⃣ Endpoint: Lihat Semua Hasil OCR dari Database
# -----------------------------
@app.get("/get_results")
def get_results():
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT id, file_name, extracted_text FROM ocr_results ORDER BY id DESC")
        results = cursor.fetchall()
        cursor.close()
        db.close()
        return {"status": "success", "data": results}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# -----------------------------
# 6️⃣ Serve Halaman Web (Frontend)
# -----------------------------
# Folder static berisi file index.html dan style.css
app.mount("/", StaticFiles(directory="static", html=True), name="static")

# -----------------------------
# Jalankan server pakai:
# uvicorn main:app --reload
# -----------------------------

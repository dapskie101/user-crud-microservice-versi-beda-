# User CRUD Microservice (Docker Compose)

Aplikasi CRUD sederhana berbasis microservice:
- **Frontend**: HTML/JS polos, disajikan via Nginx (port `3000`)
- **Backend/API**: FastAPI (Python), REST API (port `8080`)
- **Database**: PostgreSQL — simpan `name`, `email`
- **Object Storage**: MinIO — simpan foto profil (port `9000` API, `9001` console)
- **minio-init**: job sekali-jalan untuk membuat bucket MinIO otomatis saat pertama kali start

> Catatan soal "5 service": tugas menyebut *frontend, backend, api, postgres, minio*.
> Di sini **backend dan api digabung jadi satu service** (`backend`) karena backend
> itulah yang menyediakan REST API-nya — memisahkannya jadi 2 container hanya akan
> menduplikasi kode tanpa manfaat. Sebagai gantinya, service ke-5 adalah `minio-init`,
> yaitu job otomatis yang membuat bucket MinIO dan mengatur aksesnya saat `docker-compose up`
> pertama kali dijalankan. Ini praktik umum di dunia nyata (bootstrap job).

## Struktur Folder

```
user-crud-microservice/
├── docker-compose.yml
├── .env
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py            # semua endpoint REST API + validasi
│   ├── database.py        # koneksi SQLAlchemy ke PostgreSQL
│   ├── models.py          # model tabel User
│   └── minio_client.py    # upload/hapus foto ke MinIO
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── index.html
    ├── app.js
    └── style.css
```

## Cara Menjalankan

**Prasyarat**: Docker & Docker Compose sudah terinstal.

1. Buka folder project di VS Code / terminal.
2. Jalankan:

```bash
docker-compose up --build
```

3. Tunggu sampai semua container jalan (postgres & minio harus "healthy" dulu
   sebelum backend start — ini otomatis diatur lewat `depends_on` + `healthcheck`).

4. Akses:
   - Frontend (UI web): http://localhost:3000
   - Backend API: http://localhost:8080
   - Dokumentasi API otomatis (Swagger): http://localhost:8080/docs
   - MinIO Console (dashboard, lihat file yang diupload): http://localhost:9001
     - Login pakai `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` dari file `.env`

5. Untuk mematikan semua service:

```bash
docker-compose down
```

Untuk mematikan **dan** menghapus data (volume postgres & minio):

```bash
docker-compose down -v
```

## Environment Variables (`.env`)

Semua kredensial sensitif taruh di `.env`, JANGAN dihardcode di kode. Contoh isinya
sudah disediakan — silakan ganti password-nya untuk keamanan.

```env
POSTGRES_USER=admin
POSTGRES_PASSWORD=admin123
POSTGRES_DB=userdb

MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin123
MINIO_BUCKET=user-photos
```

## Endpoint REST API

| Method | Endpoint         | Deskripsi                          |
|--------|------------------|-------------------------------------|
| POST   | `/users`         | Tambah user baru (+ upload foto)    |
| GET    | `/users`         | Daftar semua user                   |
| GET    | `/users/{id}`    | Detail satu user                    |
| PUT    | `/users/{id}`    | Update user (nama/email/foto)       |
| DELETE | `/users/{id}`    | Hapus user (DB + foto di MinIO)     |
| GET    | `/health`        | Cek status API                      |

## Testing dengan `curl`

**Create (tambah user + foto):**
```bash
curl -X POST http://localhost:8080/users \
  -F "name=Budi Santoso" \
  -F "email=budi@example.com" \
  -F "photo=@/path/ke/foto.jpg"
```

**Read (daftar semua user):**
```bash
curl http://localhost:8080/users
```

**Read (detail user):**
```bash
curl http://localhost:8080/users/<user_id>
```

**Update (ganti nama saja):**
```bash
curl -X PUT http://localhost:8080/users/<user_id> \
  -F "name=Budi Santoso Update"
```

**Update (ganti foto):**
```bash
curl -X PUT http://localhost:8080/users/<user_id> \
  -F "photo=@/path/ke/foto-baru.jpg"
```

**Delete:**
```bash
curl -X DELETE http://localhost:8080/users/<user_id>
```

Atau langsung buka http://localhost:8080/docs untuk uji coba interaktif via Swagger UI
(lebih gampang daripada curl, tinggal klik "Try it out").

## Validasi yang Sudah Diimplementasikan

- Email harus format valid (regex sederhana).
- Nama tidak boleh kosong.
- Foto: hanya JPEG/PNG/WEBP/GIF, maksimal 5MB (dicek sebelum upload ke MinIO).
- Email unik (dicegah lewat constraint `UNIQUE` di PostgreSQL + ditangani error-nya).
- Saat update foto, foto lama otomatis dihapus dari MinIO (tidak numpuk sampah).
- Saat delete user, foto ikut terhapus dari MinIO (bukan cuma record di DB).

## Jaringan (Networking)

Semua service ada di custom bridge network `app-network`, jadi antar container bisa
saling komunikasi pakai nama service-nya (misal backend akses `postgres:5432` dan
`minio:9000`), tanpa perlu tahu IP address. Hanya port yang memang perlu diakses dari
luar (host machine) yang di-`expose`: `3000` (frontend), `8080` (API), `9000` &
`9001` (MinIO).

## Logging

Backend sudah pakai `logging` bawaan Python — setiap create/update/delete user dan
upload/hapus foto dicatat ke console. Lihat log-nya dengan:

```bash
docker logs -f backend
```

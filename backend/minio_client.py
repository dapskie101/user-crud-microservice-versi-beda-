import os
import uuid
import logging
from minio import Minio
from minio.error import S3Error

logger = logging.getLogger("minio_client")

MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY")
MINIO_BUCKET = os.getenv("MINIO_BUCKET")
MINIO_PUBLIC_URL = os.getenv("MINIO_PUBLIC_URL", "http://localhost:9000")

client = Minio(
    MINIO_ENDPOINT,
    access_key=MINIO_ACCESS_KEY,
    secret_key=MINIO_SECRET_KEY,
    secure=False,
)


def ensure_bucket():
    """Pastikan bucket ada. (Bucket sebenarnya sudah dibuat oleh service minio-init,
    ini cuma jaga-jaga kalau minio-init belum sempat jalan / gagal)."""
    try:
        if not client.bucket_exists(MINIO_BUCKET):
            client.make_bucket(MINIO_BUCKET)
            logger.info(f"Bucket '{MINIO_BUCKET}' berhasil dibuat")
    except S3Error as e:
        logger.error(f"Gagal cek/membuat bucket: {e}")


def upload_photo(file, content_type: str):
    """Upload file foto ke MinIO, return (filename, public_url)."""
    ext = ""
    if file.filename and "." in file.filename:
        ext = "." + file.filename.rsplit(".", 1)[-1]
    filename = f"{uuid.uuid4()}{ext}"

    file_data = file.file
    file_data.seek(0, 2)
    size = file_data.tell()
    file_data.seek(0)

    client.put_object(
        MINIO_BUCKET,
        filename,
        file_data,
        length=size,
        content_type=content_type,
    )
    url = f"{MINIO_PUBLIC_URL}/{MINIO_BUCKET}/{filename}"
    logger.info(f"Foto diupload: {filename}")
    return filename, url


def delete_photo(filename: str):
    if not filename:
        return
    try:
        client.remove_object(MINIO_BUCKET, filename)
        logger.info(f"Foto dihapus: {filename}")
    except S3Error as e:
        logger.error(f"Gagal menghapus foto {filename}: {e}")

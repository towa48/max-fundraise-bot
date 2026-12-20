"""SQL database backups to an S3-compatible object storage."""

import calendar
import logging
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import boto3

from .config import Settings
from .crypto import encrypt_bytes
from .export_database import export_database

logger = logging.getLogger(__name__)
BACKUP_PREFIX = "backups/"
BACKUP_ASSOCIATED_DATA = b"max-fundraise-bot:sql-backup:v1"


def two_months_ago(value: datetime) -> datetime:
    month = value.month - 2
    year = value.year
    if month <= 0:
        month += 12
        year -= 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def _client(settings: Settings):
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        region_name=settings.s3_region,
    )


def _validate_settings(settings: Settings) -> None:
    missing = [
        name
        for name, value in (
            ("S3_ENDPOINT", settings.s3_endpoint),
            ("S3_BUCKET", settings.s3_bucket),
            ("S3_ACCESS_KEY", settings.s3_access_key),
            ("S3_SECRET_KEY", settings.s3_secret_key),
            ("S3_REGION", settings.s3_region),
        )
        if not value
    ]
    if missing:
        raise ValueError(f"Не заданы параметры S3: {', '.join(missing)}")


def _remove_expired_backups(client, settings: Settings, cutoff: datetime) -> None:
    request = {"Bucket": settings.s3_bucket, "Prefix": BACKUP_PREFIX}
    while True:
        page = client.list_objects_v2(**request)
        expired = [
            {"Key": item["Key"]}
            for item in page.get("Contents", [])
            if item["LastModified"] < cutoff
        ]
        if expired:
            client.delete_objects(
                Bucket=settings.s3_bucket,
                Delete={"Objects": expired, "Quiet": True},
            )
        if not page.get("IsTruncated"):
            return
        request["ContinuationToken"] = page["NextContinuationToken"]


def save_database_backup(settings: Settings) -> str:
    _validate_settings(settings)
    client = _client(settings)
    with tempfile.TemporaryDirectory() as directory:
        backup_path = export_database(settings.database_path, Path(directory))
        encrypted_path = backup_path.with_name(f"{backup_path.name}.enc")
        encrypted_path.write_bytes(
            encrypt_bytes(backup_path.read_bytes(), BACKUP_ASSOCIATED_DATA)
        )
        key = f"{BACKUP_PREFIX}{encrypted_path.name}"
        client.upload_file(str(encrypted_path), settings.s3_bucket, key)
    _remove_expired_backups(client, settings, two_months_ago(datetime.now(UTC)))
    logger.info("S3-бэкап базы данных сохранен: s3://%s/%s", settings.s3_bucket, key)
    return key


async def run_s3_backup(settings: Settings) -> None:
    import asyncio

    await asyncio.to_thread(save_database_backup, settings)

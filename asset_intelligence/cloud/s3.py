"""S3-compatible backend: Cloudflare R2, Backblaze B2, MinIO, AWS S3. Credentials come ONLY from environment variables (GitHub Actions secrets in CI) and are never logged or passed to Claude or Blender.
AI_S3_ENDPOINT (e.g. https://<account>.r2.cloudflarestorage.com), AI_S3_BUCKET, AI_S3_ACCESS_KEY_ID, AI_S3_SECRET_ACCESS_KEY, AI_S3_REGION (default 'auto')."""
from __future__ import annotations
import os
from pathlib import Path
from .base import Backend, sha256_of


class S3Backend(Backend):
    name = 's3'

    def __init__(self, client=None, bucket: str | None = None):
        import boto3
        self.bucket = bucket or os.environ['AI_S3_BUCKET']
        self.c = client or boto3.client('s3', endpoint_url=os.environ.get('AI_S3_ENDPOINT') or None, aws_access_key_id=os.environ['AI_S3_ACCESS_KEY_ID'],
                                        aws_secret_access_key=os.environ['AI_S3_SECRET_ACCESS_KEY'], region_name=os.environ.get('AI_S3_REGION', 'auto'))

    def exists(self, key: str) -> bool:
        try: self.c.head_object(Bucket=self.bucket, Key=key); return True
        except Exception as e:
            code = getattr(e, 'response', {}).get('Error', {}).get('Code', '')
            if code in ('404', 'NoSuchKey', 'NotFound'): return False
            raise

    def put_file(self, local: Path, key: str) -> dict:
        skipped = self.exists(key); sha = sha256_of(local)
        if not skipped: self.c.upload_file(str(local), self.bucket, key, ExtraArgs={'Metadata': {'sha256': sha}})
        return {'key': key, 'size': Path(local).stat().st_size, 'sha256': sha, 'skipped': skipped, 'backend': self.name, 'bucket': self.bucket}

    def put_bytes(self, data: bytes, key: str) -> dict:
        self.c.put_object(Bucket=self.bucket, Key=key, Body=data); return {'key': key, 'size': len(data), 'skipped': False, 'backend': self.name, 'bucket': self.bucket}

    def get_file(self, key: str, dest: Path) -> Path:
        dest = Path(dest); dest.parent.mkdir(parents=True, exist_ok=True); self.c.download_file(self.bucket, key, str(dest)); return dest

    def delete(self, key: str) -> None: self.c.delete_object(Bucket=self.bucket, Key=key)

    def list(self, prefix: str = '') -> list[dict]:
        out, tok = [], None
        while True:
            kw = {'Bucket': self.bucket, 'Prefix': prefix, **({'ContinuationToken': tok} if tok else {})}
            r = self.c.list_objects_v2(**kw); out += [{'key': o['Key'], 'size': o['Size']} for o in r.get('Contents', [])]
            if not r.get('IsTruncated'): return out
            tok = r['NextContinuationToken']

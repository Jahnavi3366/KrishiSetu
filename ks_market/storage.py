
import os

from storages.backends.s3 import S3Storage


class PrivateSupabaseStorage(S3Storage):
    """
    Private storage for farmer, buyer and event verification documents.
    Uses the Supabase S3-compatible storage endpoint.
    """

    bucket_name = os.environ.get(
        "AWS_STORAGE_BUCKET_NAME",
        "farmer-verification"
    )

    endpoint_url = os.environ.get("AWS_S3_ENDPOINT_URL")
    region_name = os.environ.get("AWS_S3_REGION_NAME")

    access_key = os.environ.get("AWS_ACCESS_KEY_ID")
    secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY")

    default_acl = None
    querystring_auth = True
    querystring_expire = 3600
    file_overwrite = False
    custom_domain = None
    addressing_style = "path"
    signature_version = "s3v4"

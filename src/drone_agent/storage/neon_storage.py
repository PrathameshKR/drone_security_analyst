import os
from config import setting
import boto3
from botocore.config import Config

def get_s3_client():
    required=["AWS_ACCESS_KEY_ID","AWS_SECRET_ACCESS_KEY","AWS_ENDPOINT_URL_S3","AWS_REGION"]
    missing=[k for k in required if not setting(k)]
    if missing: raise RuntimeError("Missing Neon Object Storage settings: "+", ".join(missing))
    return boto3.client("s3",endpoint_url=setting("AWS_ENDPOINT_URL_S3"),
        aws_access_key_id=setting("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=setting("AWS_SECRET_ACCESS_KEY"),
        region_name=setting("AWS_REGION"),
        config=Config(s3={"addressing_style":"path"}))

def upload_bytes(bucket, key, data, content_type="application/octet-stream"):
    client=get_s3_client()
    client.put_object(Bucket=bucket,Key=key,Body=data,ContentType=content_type)
    return key

def upload_file(bucket, key, path, content_type="application/octet-stream"):
    client=get_s3_client()
    client.upload_file(path,bucket,key,ExtraArgs={"ContentType":content_type})
    return key

def download_bytes(bucket,key):
    response=get_s3_client().get_object(Bucket=bucket,Key=key)
    return response["Body"].read()

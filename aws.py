import os

import boto3

REGION = "us-east-2"

# On the Mac, use the "gig" sign-in. On Lambda, AWS supplies the sign-in itself.
on_lambda = "AWS_LAMBDA_FUNCTION_NAME" in os.environ
session = boto3.Session(profile_name=None if on_lambda else "gig", region_name=REGION)

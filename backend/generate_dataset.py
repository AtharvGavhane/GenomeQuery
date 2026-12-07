
import pandas as pd
import random
import boto3
from botocore.config import Config

random.seed(42)

# Synthetic gene information
genes = {
    "BRCA1": 17,
    "BRCA2": 13,
    "TP53": 17,
    "EGFR": 7,
    "KRAS": 12,
    "MYC": 8,
    "APC": 5,
    "PTEN": 10,
    "BRAF": 7,
    "ALK": 2
}

mutations = ["SNP", "Insertion", "Deletion"]

records = []

# Generate 500 synthetic records
for i in range(1, 501):

    gene = random.choice(list(genes.keys()))

    records.append({
        "gene_id": f"G{i:03d}",
        "gene": gene,
        "chromosome": genes[gene],
        "position": random.randint(10000, 999999),
        "mutation": random.choice(mutations),
        "expression": round(random.uniform(0, 10), 2)
    })

# Create CSV dataset
df = pd.DataFrame(records)

df.to_csv("genomic_data.csv", index=False)

print("Dataset generated successfully!")
print("Total records:", len(df))
print(df.head())

# Connect to local S3 using Floci
s3 = boto3.client(
    "s3",
    endpoint_url="http://127.0.0.1:4566",
    aws_access_key_id="test",
    aws_secret_access_key="test",
    region_name="us-east-1",
    config=Config(s3={"addressing_style": "path"})
)

# Upload dataset to S3
s3.upload_file(
    "genomic_data.csv",
    "genomic-data",
    "genomic_data.csv"
)

print("\nDataset uploaded to S3 successfully!")

# Verify uploaded file
response = s3.list_objects_v2(
    Bucket="genomic-data"
)

print("\nFiles available in S3:")

for obj in response.get("Contents", []):
    print(obj["Key"], "-", obj["Size"], "bytes")

print("\nCASE 2 DATASET SETUP COMPLETED!")

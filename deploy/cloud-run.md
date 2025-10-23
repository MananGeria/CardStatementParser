# Deploying to Google Cloud Run

This file documents how to deploy the credit card statement parser backend to Google Cloud Run using the Dockerfile in the repository. It also explains how to configure Google Cloud Storage for outputs and how to provide credentials.

Prereqs
- A Google Cloud project with billing enabled.
- gcloud CLI installed and authenticated.
- Docker installed locally (for local testing) or rely on Cloud Build.

Steps

1) Set your project and region

```powershell
gcloud config set project YOUR_PROJECT_ID
gcloud config set run/region us-central1
```

2) Create a GCS bucket for outputs (replace with a globally unique name)

```powershell
gsutil mb -l us-central1 gs://your-cc-parser-outputs
```

3) Grant the Cloud Run service account write access to the bucket

```powershell
# Get default compute service account
SERVICE_ACCOUNT=$(gcloud iam service-accounts list --filter="displayName:Compute Engine default service account" --format="value(email)")
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:$SERVICE_ACCOUNT" --role="roles/storage.objectAdmin"
```

Alternatively, create a dedicated service account and grant it `roles/storage.objectAdmin` on the bucket.

4) Build and push the image (using Cloud Build)

```powershell
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/cc-statement-parser:latest
```

5) Deploy to Cloud Run

```powershell
gcloud run deploy cc-statement-parser \
  --image gcr.io/YOUR_PROJECT_ID/cc-statement-parser:latest \
  --platform=managed \
  --region=us-central1 \
  --allow-unauthenticated \
  --set-env-vars GCS_BUCKET=your-cc-parser-outputs
```

Notes
- The app checks `GCS_BUCKET` env var. When set, parsed outputs and listings will use the bucket.
- For production, create a dedicated service account and grant least-privilege permissions to the bucket.
- You may want to increase CPU/memory in `gcloud run deploy` using `--memory` and `--cpu` flags if you plan to process large PDFs.

Local testing with Docker

```powershell
docker build -t cc-statement-parser:local .
docker run -p 8000:80 -e GCS_BUCKET=your-cc-parser-outputs cc-statement-parser:local
```

If you use local Docker testing with GCS, ensure your `gcloud auth application-default login` is set so the Cloud SDK credentials are available in the container or pass a service account key (not recommended) as a mounted file and set `GOOGLE_APPLICATION_CREDENTIALS`.

Security and persistence
- Cloud Run instances are stateless. Use GCS for file persistence.
- Consider moving uploaded PDFs to GCS as well and keeping only references in your outputs.
# Deploying to Google Cloud Run

This document shows steps to deploy the FastAPI app to Google Cloud Run using the provided Dockerfile, and how to store parsed outputs in a GCS bucket.

Prerequisites
- A Google Cloud project with billing enabled.
- gcloud CLI installed and authenticated (gcloud auth login).
- Docker installed locally (for local testing) or Cloud Build will build the image for you.
- A GCS bucket created for outputs (e.g. `my-cc-parser-outputs`).

Steps

1. Configure gcloud

```powershell
# set the project
gcloud config set project YOUR_PROJECT_ID
```

2. Build and push the container (Cloud Build recommended)

```powershell
# Build and push with Cloud Build
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/cc-statement-parser:latest
```

3. Create or reuse a service account with access to the GCS bucket

```powershell
# create service account
gcloud iam service-accounts create cc-parser-sa --display-name="CC Parser SA"

# grant storage object admin on your bucket (replace BUCKET_NAME)
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:cc-parser-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com" --role="roles/storage.admin"

# create a key (optional) if you want to run locally with the same service account
gcloud iam service-accounts keys create key.json --iam-account=cc-parser-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com
```

4. Deploy to Cloud Run

```powershell
gcloud run deploy cc-statement-parser \
  --image gcr.io/YOUR_PROJECT_ID/cc-statement-parser:latest \
  --region=us-central1 \
  --platform=managed \
  --allow-unauthenticated \
  --set-env-vars GCS_BUCKET=your-gcs-bucket-name
```

Notes
- When Cloud Run starts, it will use Application Default Credentials from the environment; if you deployed with a service account, grant it storage permissions.
- For local development and testing with GCS, set `GOOGLE_APPLICATION_CREDENTIALS` to the path of the service account key (key.json) and set `GCS_BUCKET` in your environment.

Local testing with Docker

```powershell
# build locally
docker build -t cc-statement-parser:local .

# run locally with env var and service account mounted
docker run -p 8000:80 -e GCS_BUCKET=your-gcs-bucket-name -e GOOGLE_APPLICATION_CREDENTIALS=/srv/key.json -v "${PWD}/key.json:/srv/key.json:ro" cc-statement-parser:local
```

Security & production
- Use a service account with the least privileges (only storage.objectAdmin on the outputs bucket).
- Consider storing secrets in Secret Manager and mounting them at runtime.
- Use HTTPS and set up a custom domain via Cloud Run if you want.

That's it — after deployment, point your frontend (Vercel or static host) to the Cloud Run service URL for API calls.
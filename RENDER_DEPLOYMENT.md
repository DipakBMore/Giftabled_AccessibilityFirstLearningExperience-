# Deploy LearnAble on Render

1. Push the repository including `render.yaml` and `requirements-render-frontend.txt` to your Git provider.
2. In Render, choose **New → Blueprint**, connect the repository and select the branch.
3. Supply `DATABASE_URL` with your Neon PostgreSQL connection string and `HF_API_TOKEN` with your Hugging Face token when prompted. The Blueprint does not create a Render database.
4. Review the plan and deploy. The frontend service URL opens the app. The API service exposes `/health` and `/docs`.
5. If using a different model or provider, update the backend environment variables in the Render dashboard.

The backend uses a paid instance and a 5 GB persistent disk for Chroma, uploaded files and model cache. The frontend uses a free instance, which may sleep when idle. Render charges for paid resources.

Existing Neon records do not automatically transfer local Chroma vectors or uploaded files. Re-upload or reprocess sources on the deployed instance if needed. Keep the backend disk attached across deployments.

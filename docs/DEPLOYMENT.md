# Deployment and rollback

## Verified local path
Use the README commands with one Uvicorn worker, local SQLite and Streamlit. Health checks the process, readiness checks database access, and the revision defaults to local. Restarting the API expires sessions. Records remain in the selected database.

## Optional hosted path • unverified
No account, paid resources, deploy hook or hosted application was provisioned. Recheck pricing and disable billing before selecting any service. If a provider requires payment details, stay local.

1. Review [Atlas free clusters](https://www.mongodb.com/docs/atlas/tutorial/deploy-free-tier-cluster/). Use only M0 with a dedicated limited database user. Restrict network access to authorized egress addresses. Set DATABASE=mongo, MONGODB_URI and DATABASE_NAME in backend secrets. Provision demo accounts locally against that same database. Avoid unrestricted network rules.
2. Review [Render free service limits](https://render.com/docs/free). A service may sleep and lose filesystem changes. Never use hosted SQLite for durable data. Use Python 3.12, build with pip install -r requirements.txt and run python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT with one worker. Set APP_ENV=production, JWT_SECRET to a private random value of at least 32 characters (startup configuration only), SANDBOX_MODE=fixture and the database settings. Use /ready. Disable automatic deploys. The repository root render.yaml Blueprint encodes these settings on the free instance type with automatic deploys off and a generated JWT_SECRET. Enter MONGODB_URI in the dashboard when prompted.
3. Only after confirming free access and review controls, set the GitHub production environment secret RENDER_DEPLOY_HOOK to the Render hook including its key query string and variable PUBLIC_API to the HTTPS origin without a trailing slash. Set repository variable ENABLE_FREE_DEPLOY=true. The workflow checks successful main push CI and current main SHA before [deploying by ref](https://render.com/docs/deploy-hooks). Verify the readiness revision and health endpoint. Initial manual provisioning is outside this gate.
4. For [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/edit-your-app), set API_URL to the verified HTTPS backend and entry point frontend/streamlit_app.py. Connected branch edits may deploy immediately. Use a manually promoted reviewed release branch. No CI gate for the frontend has been verified.
5. Smoke test sign-in, a synthetic report, restart persistence, role denial, approval and logout. Record the actual revision and URL only after verification.

## Rollback
Disable further deployments and preserve a database backup. Identify the last healthy revision from a successful run, revert the faulty change in a reviewed commit, and rerun all required checks. Re-enable the gate for a verified main push. Confirm the new SHA, readiness, login, existing records and sandbox behavior. Revert frontend promotion separately. Escalate incompatible data changes before restoring a backup. Rollback has not been exercised on a host.

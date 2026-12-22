# GitHub Actions & Self-Hosted Runner Setup (Smart Dine)

This guide covers the manual secret and runner steps required so you never paste passwords or tokens into code or chat.

## 1. Repository Secrets
Open your GitHub repository:
`https://github.com/MuhammadQasimTasleem/Smart_Dine_devops`

Go to **Settings → Secrets and variables → Actions → New repository secret** and add:
1. `DOCKERHUB_USERNAME` = `qdev31205`
2. `DOCKERHUB_TOKEN` = your Docker Hub Personal Access Token (**Docker Hub → Account Settings → Personal access tokens → Generate new token**, Read & Write permissions)

## 2. Create the Local Kubernetes Secret (Once)
Run this in PowerShell on your PC (replace placeholders with your own strong values):

```powershell
$pgPass = "YOUR_STRONG_PASSWORD"
$djSecret = "YOUR_LONG_RANDOM_DJANGO_SECRET_KEY"

kubectl create secret generic smartdine-secrets `
  --from-literal=POSTGRES_DB=smartdine `
  --from-literal=POSTGRES_USER=smartdine `
  --from-literal=POSTGRES_PASSWORD="$pgPass" `
  --from-literal=DJANGO_SECRET_KEY="$djSecret" `
  --from-literal=DATABASE_URL="postgresql://smartdine:$pgPass@db:5432/smartdine"
```

## 3. Register the Windows Self-Hosted Runner
1. Open **Settings → Actions → Runners → New self-hosted runner**.
2. Choose **Windows** and **x64**.
3. Open PowerShell and run the exact download, extract, `config.cmd`, and `run.cmd` commands GitHub displays (including your one-time registration token).
4. Keep the runner terminal open (or run it as a service) while pushing to `main` so the `deploy-kubernetes` job runs on your PC against Docker Desktop Kubernetes.
5. Make sure Docker Desktop is running and `kubectl config current-context` returns `docker-desktop`.

## 4. Pipeline Behavior
- **Pull requests & non-`main` branches:** runs `backend-build-test` and `frontend-build-test` only.
- **Push to `main`:** runs build & tests → builds & pushes all 3 images (`smart-dine-backend`, `smart-dine-frontend`, `smart-dine-db`) to Docker Hub → deploys to local Kubernetes via your self-hosted runner.

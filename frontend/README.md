# Resume Updater frontend

Vite UI for pasting a job link, uploading a resume, and viewing pipeline results.

## Develop

Start the API from `backend/` first, then:

```bash
npm install
npm run dev
```

The Vite server proxies `/api` to `http://127.0.0.1:8000`.

## Docker

The image is built from the repository root:

```bash
docker compose up --build
```

`nginx.conf` in this folder proxies `/api` to the `api` service.

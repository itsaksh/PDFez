# Hosting PDFez as a website

PDFez is a Streamlit app. Everything it needs is in this repo: `Dockerfile`, `requirements.txt`, `app.py`.

## Facts a host needs
| | |
|---|---|
| Entry point | `app.py` (Streamlit) |
| Start command | `streamlit run app.py --server.address=0.0.0.0 --server.port=$PORT --server.headless=true` |
| Docker | `Dockerfile` in the repo root (honours `$PORT`, default 8501, runs as a non-root user) |
| Python | 3.12 |
| Memory | **2 GB recommended** (1 GB works for small PDFs; PDF → Word needs the most) |
| Health check | `GET /_stcore/health` → `ok` |
| Needs WebSockets | **Yes** (Streamlit uses them; the host/proxy must allow WebSocket upgrades) |
| Optional env var | `PDFEZ_PASSWORD` – if set, visitors must enter it before using the site |
| Storage | None needed. Files are processed in memory and never saved on the server. |
| Max upload | 50 MB (`.streamlit/config.toml`) |

> ⚠ Without `PDFEZ_PASSWORD`, anyone with the link can use (and load) the site. Set a password for private use.

## Easiest free option: Streamlit Community Cloud
1. Go to <https://share.streamlit.io>, sign in with GitHub, click **Create app**.
2. Repository `itsaksh/PDFez`, branch `main`, main file `app.py`. In *Advanced settings → Secrets* add
   `PDFEZ_PASSWORD = "choose-a-long-password"` (optional). Deploy.
   (Free tier has ~1 GB RAM: fine for normal PDFs, large ones may fail.)

## Docker anywhere (Render, Railway, Fly.io, a VPS…)
```bash
docker build -t pdfez .
docker run -p 8501:8501 -e PDFEZ_PASSWORD=choose-a-long-password pdfez
```
On a VPS with a domain, `docker compose up -d --build` also starts Caddy for automatic HTTPS
(set your domain in `deploy/Caddyfile`, and `PDFEZ_PASSWORD` in a `.env` file).

---

## Ready-to-paste brief for Manus (or any AI agent)

> Deploy the public GitHub repository **https://github.com/itsaksh/PDFez** as a live website and give me the URL.
>
> It is a Streamlit app (Python 3.12). Entry point `app.py`; a working `Dockerfile` is in the repo root and honours
> the `PORT` environment variable (default 8501). Start command:
> `streamlit run app.py --server.address=0.0.0.0 --server.port=$PORT --server.headless=true`.
> Install dependencies from `requirements.txt`. The host must support WebSockets and give the app at least 2 GB of RAM
> (1 GB minimum). Health check path: `/_stcore/health`. No database or persistent storage is needed.
>
> Set the environment variable `PDFEZ_PASSWORD` to a strong password I will give you (or generate one and tell me),
> so only people with the password can use the site. Use HTTPS. Do not change the code; if the build fails, tell me
> the error instead of rewriting the app. Read `DEPLOY.md` in the repo for details.
>
> When it is live, open the URL, upload a small PDF, click on some text and edit it, and confirm it works, then send
> me the link.

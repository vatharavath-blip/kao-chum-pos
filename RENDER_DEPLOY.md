# Deploy ផ្ទះគោជុំ (Kao Chum BBQ POS) Web Portal on Render

This project hosts both web portals over Render HTTPS:
- **Portal & Login:** `/`
- **Staff Tablet Order Web:** `/staff`
- **Manager System Web:** `/manager`
- **Render Health Check:** `/healthz`

## Option 1: Deploy with Render Blueprint (`render.yaml`) — Recommended
1. Create a GitHub repository (e.g., `kao-chum-pos`) and upload the project files (**`.gitignore`** automatically excludes large `.exe`, `dist/`, `build/`, and `Python/` folders).
2. Open [Render Blueprints](https://dashboard.render.com/blueprints) -> click **New Blueprint Instance**.
3. Select your GitHub repository -> Render reads **`render.yaml`** automatically:
   - **Runtime:** Python `3.11.9` (`singapore` region)
   - **Build Command:** `pip install -r requirements-web.txt`
   - **Start Command:** `python restaurant_pos/run_web_server.py`
   - **Health Check:** `/healthz`
4. Click **Apply** and wait ~30 seconds for Render to give your live `https://...onrender.com` URL.

## Option 2: Manual Web Service on Render
- **Runtime:** Python 3
- **Build Command:** `pip install -r requirements-web.txt`
- **Start Command:** `python restaurant_pos/run_web_server.py`
- **Health Check Path:** `/healthz`

## Database Persistence on Render
- **Free Tier:** SQLite runs immediately with your menu, categories, tables, and default accounts (`cashier` / `cashier`, `admin` / `admin`). Because Render Free containers reset local disk on redeploy/sleep, use **Settings -> Database Backup (.db) / Restore (.db)** in `/manager` to download/upload your data anytime.
- **Starter+ Persistent Disk:** Attach a Render Disk mounted at `/var/data` and set environment variable `POS_DB_DIR=/var/data`. The server automatically copies your initial database into `/var/data/restaurant.db` on first boot and saves uploaded food photos in `/var/data/uploads/foods/`.

## Desktop POS App Link
Open the desktop POS app, click **🌐 Web Access** in the sidebar, paste your `https://<your-app>.onrender.com` URL, and click **Save URL**.

# 🚀 Deploy to Streamlit Community Cloud (Free)

## Step 1: Push code to GitHub

1. Create a GitHub repository (e.g., `bc-lottery-manager`)
2. Upload these files:
   - `app.py`
   - `requirements.txt`
3. Commit and push to `main` branch

## Step 2: Deploy on Streamlit Cloud

1. Go to: **https://share.streamlit.io**
2. Sign in with your GitHub account
3. Click **"New app"**
4. Fill in:
   - **Repository:** your-username/bc-lottery-manager
   - **Branch:** main
   - **Main file path:** app.py
5. Click **"Deploy"**

## Step 3: Get your public link

Streamlit will build and deploy your app. You'll get a URL like:
```
https://your-app-name.streamlit.app
```

Share this link with anyone — they can access it from phone or desktop.

## 📁 Files needed in repo

| File | Purpose |
|------|---------|
| `app.py` | Main application code |
| `requirements.txt` | Python dependencies |

## 💡 Tips

- The SQLite database (`lottery_data.db`) is created automatically on first run
- Each deployment gets its own database instance
- If you update `app.py`, push to GitHub and the app auto-redeploys
- Free tier has some limits (CPU, memory, concurrent users) but works well for a teacher lottery pool

# Deploying MoneyBuffer UK on Streamlit Community Cloud

MoneyBuffer UK is ready to run on Streamlit Community Cloud without API keys, secrets, or external data services. The app opens on an example budget and reads no data files at start-up.

## 1. Push to GitHub

Create a GitHub repository and push the project:

```bash
git init
git add .
git commit -m "Prepare MoneyBuffer UK Streamlit MVP"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/moneybuffer-uk.git
git push -u origin main
```

If the repository already exists, commit the latest changes and push to the default branch used by Streamlit Community Cloud.

## 2. Create the Streamlit App

1. Go to [Streamlit Community Cloud](https://share.streamlit.io/).
2. Select **New app**.
3. Choose the GitHub repository and branch.
4. Set the main file path to:

```text
app/streamlit_app.py
```

5. Deploy the app.

## 3. Verify the App Loads

After deployment, open the Streamlit app URL and check:

- the page opens on the hero, with the navigation links below the Community Cloud toolbar and clickable
- the form shows an example budget and the score updates when a figure is changed
- the stress test presets change the comparison and the chart
- the message check runs on one of the examples without any API key
- the PDF and text downloads work

## 4. Data and Secrets

No secrets are required. The repository contains synthetic data only, used by the tests and the diagnostics scripts.

Figures and messages entered on the page are processed on the server for that visit. The app does not save them.

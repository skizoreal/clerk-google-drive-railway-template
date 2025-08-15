from flask import Flask, redirect, url_for, session, request
from clerk_sdk import Clerk
from clerk_sdk.middleware import ClerkMiddleware
import os
import google.oauth2.credentials
import google_auth_oauthlib.flow
from googleapiclient.discovery import build

app = Flask(__name__)
app.config["CLERK_API_KEY"] = os.environ.get("CLERK_API_KEY")
app.wsgi_app = ClerkMiddleware(app.wsgi_app)

# Google Drive API setup
CLIENT_SECRETS_FILE = "client_secrets.json"
SCOPES = ["https://www.googleapis.com/auth/drive.metadata.readonly"]

@app.route("/")
def index():
    user = session.get("user")
    if not user:
        return redirect(url_for("sign_in"))
    if 'credentials' not in session:
        return redirect(url_for('oauth2authorize'))
    return f"Hello, {user['first_name']}! <a href='/drive-files'>View Drive Files</a>"

@app.route("/sign-in")
def sign_in():
    return redirect(os.environ.get("CLERK_SIGN_IN_URL"))

@app.route("/sign-out")
def sign_out():
    session.clear()
    return redirect(url_for("index"))

@app.route("/protected")
def protected():
    user = session.get("user")
    if not user:
        return redirect(url_for("sign_in"))
    return "This is a protected route."

@app.route('/oauth2authorize')
def oauth2authorize():
    flow = google_auth_oauthlib.flow.Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, scopes=SCOPES)
    flow.redirect_uri = url_for('oauth2callback', _external=True)
    authorization_url, state = flow.authorization_url(
        access_type='offline', include_granted_scopes='true')
    session['state'] = state
    return redirect(authorization_url)

@app.route('/oauth2callback')
def oauth2callback():
    state = session['state']
    flow = google_auth_oauthlib.flow.Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, scopes=SCOPES, state=state)
    flow.redirect_uri = url_for('oauth2callback', _external=True)
    authorization_response = request.url
    flow.fetch_token(authorization_response=authorization_response)
    credentials = flow.credentials
    session['credentials'] = credentials_to_dict(credentials)
    return redirect(url_for('index'))

@app.route('/drive-files')
def drive_files():
    user = session.get("user")
    if not user or 'credentials' not in session:
        return redirect(url_for("sign_in"))

    credentials = google.oauth2.credentials.Credentials(**session['credentials'])
    drive = build('drive', 'v3', credentials=credentials)
    files = drive.files().list().execute().get('files', [])
    
    file_list = "<h1>Google Drive Files:</h1><ul>"
    for file in files:
        file_list += f"<li>{file.get('name')}</li>"
    file_list += "</ul>"
    
    return file_list

def credentials_to_dict(credentials):
  return {'token': credentials.token,
          'refresh_token': credentials.refresh_token,
          'token_uri': credentials.token_uri,
          'client_id': credentials.client_id,
          'client_secret': credentials.client_secret,
          'scopes': credentials.scopes}

if __name__ == "__main__":
    os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
    app.run(debug=True)
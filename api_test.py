import os
import google_auth_oauthlib.flow
import googleapiclient.discovery
import googleapiclient.errors

from dotenv import load_dotenv


# Load environment variables. (API keys).
load_dotenv()

YOUTUBE_API_KEY = os.getenv("API_KEY")
API_SERVICE_NAME = "youtube"
API_VERSION = "v3"

scopes = ["https://www.googleapis.com/auth/youtube.readonly"]

def main():
    # flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(".env", scopes)
    # credentials = flow.run_console()
    # print(f'key: {YOUTUBE_API_KEY}')
    # print(f'service name: {API_SERVICE_NAME}')
    # print(f'version: {API_VERSION}')
    youtube = googleapiclient.discovery.build(API_SERVICE_NAME, API_VERSION, developerKey=YOUTUBE_API_KEY)

    request = youtube.channels().list(
        part="snippet,contentDetails,statistics",
        id="UC_x5XG1OV2P6uZZ5FSM9Ttw"
    )

    response = request.execute()

    print(response)


if __name__ == "__main__":
    main()


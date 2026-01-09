"""
Spotify AI Playlist Generator
A Flask application that creates personalized Spotify playlists using AI-generated artwork and descriptions.
"""

import os
import base64
import io
import random
from typing import Dict, List, Tuple, Optional

import requests
import spotipy
import openai
from flask import Flask, redirect, request, session, render_template, url_for
from spotipy.oauth2 import SpotifyOAuth
from PIL import Image

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', os.urandom(24))

# Configuration
SPOTIPY_CLIENT_ID = os.environ.get('SPOTIPY_CLIENT_ID')
SPOTIPY_CLIENT_SECRET = os.environ.get('SPOTIPY_CLIENT_SECRET')
SPOTIPY_REDIRECT_URI = os.environ.get('SPOTIPY_REDIRECT_URI', 'http://localhost:5000/callback')
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
SCOPE = "playlist-read-private playlist-read-collaborative playlist-modify-public playlist-modify-private ugc-image-upload user-top-read"

# Initialize OpenAI
openai.api_key = OPENAI_API_KEY

# Initialize Spotify OAuth
sp_oauth = SpotifyOAuth(
    client_id=SPOTIPY_CLIENT_ID,
    client_secret=SPOTIPY_CLIENT_SECRET,
    redirect_uri=SPOTIPY_REDIRECT_URI,
    scope=SCOPE,
    cache_handler=None
)

# Camelot Wheel mapping for harmonic mixing
CAMELOT_WHEEL = {
    (0, 1): "8B", (0, 0): "5A",
    (1, 1): "3B", (1, 0): "12A",
    (2, 1): "10B", (2, 0): "7A",
    (3, 1): "5B", (3, 0): "2A",
    (4, 1): "12B", (4, 0): "9A",
    (5, 1): "7B", (5, 0): "4A",
    (6, 1): "2B", (6, 0): "11A",
    (7, 1): "9B", (7, 0): "6A",
    (8, 1): "4B", (8, 0): "1A",
    (9, 1): "11B", (9, 0): "8A",
    (10, 1): "6B", (10, 0): "3A",
    (11, 1): "1B", (11, 0): "10A"
}

REVERSE_CAMELOT_WHEEL = {v: k for k, v in CAMELOT_WHEEL.items()}

ADJACENT_KEYS = {
    "1A": ["12A", "2A", "1B"], "1B": ["12B", "2B", "1A"],
    "2A": ["1A", "3A", "2B"], "2B": ["1B", "3B", "2A"],
    "3A": ["2A", "4A", "3B"], "3B": ["2B", "4B", "3A"],
    "4A": ["3A", "5A", "4B"], "4B": ["3B", "5B", "4A"],
    "5A": ["4A", "6A", "5B"], "5B": ["4B", "6B", "5A"],
    "6A": ["5A", "7A", "6B"], "6B": ["5B", "7B", "6A"],
    "7A": ["6A", "8A", "7B"], "7B": ["6B", "8B", "7A"],
    "8A": ["7A", "9A", "8B"], "8B": ["7B", "9B", "8A"],
    "9A": ["8A", "10A", "9B"], "9B": ["8B", "10B", "9A"],
    "10A": ["9A", "11A", "10B"], "10B": ["9B", "11B", "10A"],
    "11A": ["10A", "12A", "11B"], "11B": ["10B", "12B", "11A"],
    "12A": ["11A", "1A", "12B"], "12B": ["11B", "1B", "12A"]
}


def get_spotify_client() -> spotipy.Spotify:
    """Get authenticated Spotify client."""
    token_info = session.get("token_info")
    if not token_info:
        raise Exception("User not authenticated")

    if sp_oauth.is_token_expired(token_info):
        token_info = sp_oauth.refresh_access_token(token_info['refresh_token'])
        session['token_info'] = token_info

    return spotipy.Spotify(auth=token_info["access_token"])


def convert_image_to_base64(image_response: requests.Response) -> str:
    """
    Convert image to base64-encoded JPEG under 256KB for Spotify API.

    Args:
        image_response: Response object containing image data

    Returns:
        Base64-encoded JPEG string
    """
    image = Image.open(io.BytesIO(image_response.content))
    image = image.resize((640, 640))

    # Try different quality levels to get under 256KB
    for quality in range(80, 0, -20):
        with io.BytesIO() as jpeg_buffer:
            image = image.convert('RGB')
            image.save(jpeg_buffer, format='JPEG', quality=quality)
            jpeg_data = jpeg_buffer.getvalue()

            if len(jpeg_data) <= 256 * 1024:
                break

    if len(jpeg_data) > 256 * 1024:
        raise ValueError("Image exceeds 256KB limit. Consider further compression.")

    return base64.b64encode(jpeg_data).decode('utf-8')


def get_track_info(uri: str) -> Tuple[str, str, str]:
    """
    Get track information from Spotify.

    Args:
        uri: Spotify track URI or ID

    Returns:
        Tuple of (track_name, artist_name, full_uri)
    """
    sp = get_spotify_client()
    track = sp.track(uri)
    return (
        track['name'],
        track['artists'][0]['name'],
        track['uri']
    )


def parse_form_parameters(form: Dict) -> Dict:
    """
    Parse form data and extract playlist generation parameters.

    Args:
        form: Form data dictionary

    Returns:
        Dictionary containing parsed parameters
    """
    uri = form.get('uri', '').strip()

    # If no URI provided, use user's top track
    if not uri:
        sp = get_spotify_client()
        results = sp.current_user_top_tracks(time_range='short_term', limit=1)
        if results['items']:
            top_track = results['items'][0]
            uri = top_track['id']
    else:
        # Extract track ID from Spotify URL
        if '/track/' in uri:
            uri = uri.split("/track/")[1].split("?")[0]
        elif ':' in uri:
            uri = uri.split(':')[-1]

    # Parse audio feature preferences
    spotify_params = {}

    danceability = form.get('danceability')
    if danceability == "High":
        spotify_params['target_danceability'] = 0.85
    elif danceability == "Medium":
        spotify_params['target_danceability'] = 0.5
    elif danceability == "Low":
        spotify_params['target_danceability'] = 0.2

    energy = form.get('energy')
    if energy == "High":
        spotify_params['target_energy'] = 0.85
    elif energy == "Medium":
        spotify_params['target_energy'] = 0.5
    elif energy == "Low":
        spotify_params['target_energy'] = 0.2

    popularity = form.get('popularity')
    if popularity == "High":
        spotify_params['min_popularity'] = 65
    elif popularity == "Medium":
        spotify_params['min_popularity'] = 40
    elif popularity == "Low":
        spotify_params['max_popularity'] = 40

    valence = form.get('valence')
    if valence == "Happy":
        spotify_params['target_valence'] = 0.8
    elif valence == "Neutral":
        spotify_params['target_valence'] = 0.5
    elif valence == "Sad":
        spotify_params['target_valence'] = 0.2

    track_type = form.get('type')
    if track_type == "Vocal":
        spotify_params['target_instrumentalness'] = 0.2
    elif track_type == "Instrumental":
        spotify_params['target_instrumentalness'] = 0.8

    return {
        'uri': uri,
        'create_playlist': form.get('createplaylist') == 'checked',
        'include_seed': form.get('includelink') == 'checked',
        'song_count': int(form.get('songnum', 10)),
        'art_style': form.get('art', 'Dali'),
        'spotify_params': spotify_params
    }


def generate_ai_content(track_name: str, artist_name: str, art_style: str) -> Tuple[str, str, str, str]:
    """
    Generate AI content for playlist (title, description, cover art).

    Args:
        track_name: Name of the seed track
        artist_name: Artist of the seed track
        art_style: Art style for cover generation

    Returns:
        Tuple of (title, description, base64_image, image_url)
    """
    # Extract themes from the song
    response = openai.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Analyze the song provided using both lyrics and musical content. Provide five individual themes (3-5 words each) that capture the essence of the track."},
            {"role": "user", "content": f"The song is {track_name} by {artist_name}. Provide your answer in brackets []"}
        ]
    )
    phrases = response.choices[0].message.content

    # Generate album title
    title_length = random.randint(1, 4)
    response = openai.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": f"Use the phrases provided in brackets to create a legendary album title. It should be {title_length} words long. Keep it from being corny, make it unique and in the style of a classic rock album title."},
            {"role": "user", "content": f"These are the phrases {phrases}"}
        ]
    )
    title = response.choices[0].message.content.strip('"*')

    # Generate cover art
    response = openai.images.generate(
        model="dall-e-2",
        prompt=f"In the style of {art_style}, create a single image to be used as a textless album cover with themes of these phrases: ({phrases}). Do not include text. Make it look like a classic vinyl cover.",
        n=1,
        size="1024x1024"
    )
    image_url = response.data[0].url
    image_response = requests.get(image_url)
    base64_image = convert_image_to_base64(image_response)

    # Generate description
    response = openai.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Create a short (max 20 words) compilation album description, starting with 'Inspired by [song] by [artist]'."},
            {"role": "user", "content": f"The song is {track_name} by {artist_name}."}
        ]
    )
    description = response.choices[0].message.content

    return title, description, base64_image, image_url


def get_camelot_key(key: int, mode: int) -> Optional[str]:
    """Convert Spotify key/mode to Camelot notation."""
    return CAMELOT_WHEEL.get((key, mode))


def get_adjacent_keys(camelot: str) -> List[str]:
    """Get harmonically compatible keys."""
    return ADJACENT_KEYS.get(camelot, [])


def find_next_track(
    seed_uri: str,
    existing_tracks: List[Dict],
    target_camelot: str,
    target_tempo: int,
    spotify_params: Dict,
    original_uri: str
) -> Optional[Tuple[Dict, str, str]]:
    """
    Find next track that fits the playlist flow.

    Args:
        seed_uri: URI to seed recommendations
        existing_tracks: List of tracks already in playlist
        target_camelot: Target Camelot key
        target_tempo: Target tempo
        spotify_params: Additional Spotify parameters
        original_uri: Original seed track URI

    Returns:
        Tuple of (track_info, new_uri, new_camelot) or None
    """
    sp = get_spotify_client()

    # Get next compatible key
    adjacent = get_adjacent_keys(target_camelot)
    if not adjacent:
        return None

    new_camelot = random.choice(adjacent)
    param_key, param_mode = REVERSE_CAMELOT_WHEEL.get(new_camelot, (None, None))

    if param_key is None:
        return None

    # Alternate between seed track and original track
    seed_tracks = [seed_uri]

    try:
        recommendations = sp.recommendations(
            seed_tracks=seed_tracks,
            limit=10,
            max_tempo=target_tempo + 6,
            min_tempo=target_tempo - 6,
            target_key=param_key,
            target_mode=param_mode,
            **spotify_params
        )
    except Exception as e:
        print(f"Recommendation error: {e}")
        return None

    # Find suitable track
    existing_names = {track['name'] for track in existing_tracks}

    for track in recommendations["tracks"]:
        track_name = track["name"]
        track_artists = ", ".join([artist["name"] for artist in track["artists"]])

        # Skip duplicates
        if track_name in existing_names:
            continue

        # Skip if same artist as previous track
        if existing_tracks and track["artists"][0]["name"] == existing_tracks[-1]["artist"].split(",")[0]:
            continue

        track_info = {
            "name": track_name,
            "artist": track_artists,
            "uri": track["uri"]
        }

        new_uri = track["uri"].replace("spotify:track:", "")
        return track_info, new_uri, new_camelot

    return None


def create_spotify_playlist(tracks: List[Dict], title: str, description: str, cover_image: str):
    """
    Create playlist on Spotify with tracks and cover art.

    Args:
        tracks: List of track dictionaries
        title: Playlist title
        description: Playlist description
        cover_image: Base64-encoded cover image
    """
    sp = get_spotify_client()

    # Get user ID
    user_info = sp.current_user()
    username = user_info['id']

    # Create playlist
    new_playlist = sp.user_playlist_create(
        user=username,
        name=title,
        public=True,
        description=description
    )

    # Add tracks
    track_uris = [track['uri'] for track in tracks]
    sp.playlist_add_items(playlist_id=new_playlist['id'], items=track_uris)

    # Upload cover art
    try:
        sp.playlist_upload_cover_image(playlist_id=new_playlist['id'], image_b64=cover_image)
    except Exception as e:
        print(f"Failed to upload cover image: {e}")


@app.route('/')
def index():
    """Landing page - redirect to Spotify auth."""
    auth_url = sp_oauth.get_authorize_url()
    return redirect(auth_url)


@app.route("/callback")
def callback():
    """Spotify OAuth callback."""
    code = request.args.get("code")
    token_info = sp_oauth.get_access_token(code)
    session["token_info"] = token_info
    return redirect(url_for("form"))


@app.route("/form")
def form():
    """Display playlist configuration form."""
    return render_template('form.html')


@app.route("/process", methods=["POST"])
def process():
    """Process form and generate playlist."""
    token_info = session.get("token_info")
    if not token_info:
        return redirect(url_for('index'))

    try:
        # Parse parameters
        params = parse_form_parameters(request.form.to_dict())

        # Get seed track info
        track_name, artist_name, full_uri = get_track_info(params['uri'])

        # Generate AI content
        title, description, cover_image, image_url = generate_ai_content(
            track_name,
            artist_name,
            params['art_style']
        )

        # Initialize playlist
        playlist = []
        if params['include_seed']:
            playlist.append({
                "name": track_name,
                "artist": artist_name,
                "uri": full_uri
            })

        # Get initial track audio features
        sp = get_spotify_client()
        audio_features = sp.audio_features([full_uri])[0]
        target_tempo = round(audio_features["tempo"])
        key = audio_features["key"]
        mode = audio_features["mode"]
        current_camelot = get_camelot_key(key, mode)

        # Build playlist
        current_uri = params['uri']
        for _ in range(params['song_count']):
            result = find_next_track(
                current_uri,
                playlist,
                current_camelot,
                target_tempo,
                params['spotify_params'],
                full_uri
            )

            if result is None:
                break

            track_info, new_uri, new_camelot = result
            playlist.append(track_info)
            current_uri = new_uri
            current_camelot = new_camelot

        # Create playlist if requested
        playlist_created = False
        if params['create_playlist'] and playlist:
            create_spotify_playlist(playlist, title, description, cover_image)
            playlist_created = True

        return render_template(
            'result.html',
            album_art_url=image_url,
            title=title,
            description=description,
            set_list=playlist,
            playlist_created=playlist_created
        )

    except Exception as e:
        return render_template('error.html', error=str(e))


@app.route('/logout')
def logout():
    """Logout and clear session."""
    session.pop('token_info', None)
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)

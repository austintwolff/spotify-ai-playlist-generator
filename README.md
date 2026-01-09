# 🎵 Spotify AI Playlist Generator

An intelligent Flask web application that creates harmonically-mixed Spotify playlists with AI-generated artwork and descriptions. Uses the Camelot Wheel for smooth harmonic transitions between tracks and leverages OpenAI to generate unique album art in various artistic styles.

## Features

- **Harmonic Mixing**: Uses the Camelot Wheel system to ensure smooth transitions between tracks based on musical key
- **AI-Generated Album Art**: Creates unique cover art using DALL-E in styles from Dalí to Warhol
- **AI-Powered Descriptions**: Generates creative playlist titles and descriptions based on the seed track
- **Customizable Parameters**: Fine-tune your playlist with options for:
  - Danceability
  - Energy level
  - Mood (valence)
  - Popularity
  - Vocal vs. Instrumental tracks
- **Automatic Playlist Creation**: Optionally creates the playlist directly in your Spotify account with custom cover art
- **Smart Track Selection**: Avoids duplicate tracks and consecutive songs from the same artist

## How It Works

1. **Seed Track**: Start with your current top track or provide a specific Spotify track URL
2. **Audio Analysis**: Analyzes the seed track's tempo, key, and musical characteristics
3. **Harmonic Flow**: Uses Camelot Wheel notation to find tracks in compatible keys
4. **Recommendation Engine**: Spotify's recommendation API finds tracks matching your preferences and harmonic criteria
5. **AI Enhancement**: OpenAI generates themed artwork and a creative playlist description
6. **Playlist Creation**: Automatically creates and populates a Spotify playlist with cover art

## Technology Stack

- **Backend**: Python, Flask
- **Music**: Spotify Web API (via Spotipy)
- **AI**: OpenAI API (GPT-4, DALL-E 2)
- **Image Processing**: Pillow (PIL)
- **Authentication**: OAuth 2.0 (Spotify)

## Prerequisites

- Python 3.8+
- Spotify Developer Account
- OpenAI API Account

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/austintwolff/spotify-ai-playlist-generator.git
cd spotify-ai-playlist-generator
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Spotify Developer App

1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Create a new app
3. Add `http://localhost:5000/callback` to Redirect URIs
4. Note your Client ID and Client Secret

### 5. Get OpenAI API Key

1. Go to [OpenAI Platform](https://platform.openai.com/api-keys)
2. Create a new API key
3. Copy the key

### 6. Configure Environment Variables

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your actual values:

```env
SPOTIPY_CLIENT_ID=your_spotify_client_id
SPOTIPY_CLIENT_SECRET=your_spotify_client_secret
SPOTIPY_REDIRECT_URI=http://localhost:5000/callback
OPENAI_API_KEY=your_openai_api_key
FLASK_SECRET_KEY=your_random_secret_key
```

Generate a secure Flask secret key:

```bash
python -c "import os; print(os.urandom(24).hex())"
```

## Usage

### 1. Start the Application

```bash
python app.py
```

The app will run at `http://localhost:5000`

### 2. Authenticate with Spotify

- Visit `http://localhost:5000` in your browser
- Click to authorize the app with your Spotify account
- Grant the necessary permissions

### 3. Configure Your Playlist

- **Track URL**: Paste a Spotify track link or leave empty to use your top track
- **Number of Songs**: Choose how many tracks to generate (1-50)
- **Art Style**: Select an artistic style for the cover art
- **Audio Preferences**: Set danceability, energy, mood, popularity, and track type
- **Options**: Choose to include the seed track and/or create the playlist automatically

### 4. Generate!

Click "Generate Playlist" and wait while the app:
- Analyzes your seed track
- Finds harmonically compatible songs
- Generates AI artwork and description
- Creates the playlist on Spotify (if selected)

## Understanding Harmonic Mixing

The app uses the **Camelot Wheel**, a system that assigns musical keys a number and letter:
- Numbers 1-12 represent the 12 musical keys
- Letters A (minor) and B (major) represent the mode

Compatible transitions:
- Same key (e.g., 8B → 8B)
- Adjacent numbers (e.g., 8B → 7B or 9B)
- Same number, different mode (e.g., 8B → 8A)

This creates smooth, DJ-quality transitions between tracks.

## Project Structure

```
spotify-ai-playlist-generator/
├── app.py                 # Main application
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── .gitignore            # Git ignore rules
├── README.md             # This file
└── templates/            # HTML templates
    ├── base.html         # Base template
    ├── form.html         # Configuration form
    ├── result.html       # Playlist results
    └── error.html        # Error page
```

## API Usage & Costs

### Spotify API
- **Free tier**: Sufficient for personal use
- **Rate limits**: 180 requests per minute

### OpenAI API
- **GPT-4 Mini**: ~$0.0001-0.0002 per playlist (text generation)
- **DALL-E 2**: ~$0.02 per image (1024x1024)
- **Estimated cost**: ~$0.02-0.03 per playlist generated

## Features Explained

### Audio Parameters

- **Danceability**: How suitable a track is for dancing (0.0 to 1.0)
- **Energy**: Intensity and activity level (0.0 to 1.0)
- **Valence**: Musical positiveness/happiness (0.0 to 1.0)
- **Popularity**: Mainstream appeal (0 to 100)
- **Instrumentalness**: Likelihood of no vocals (0.0 to 1.0)

### Art Styles

Choose from famous artists' styles:
- Salvador Dalí (Surrealism)
- Vincent van Gogh (Post-Impressionism)
- Pablo Picasso (Cubism)
- Claude Monet (Impressionism)
- Andy Warhol (Pop Art)
- Wassily Kandinsky (Abstract)

## Troubleshooting

### "User not authenticated" Error
- Clear your browser cookies and re-authenticate
- Ensure your Spotify app's redirect URI matches exactly

### Image Upload Fails
- The app compresses images to <256KB for Spotify's API
- If it still fails, the playlist will be created without cover art

### No Recommendations Found
- Try loosening your audio parameters (set some to "Any")
- Choose a different seed track
- Increase the tempo range tolerance

### OpenAI Rate Limits
- Free tier: 3 requests per minute
- Paid tier: Higher limits based on usage tier
- Wait a minute between generations if hitting limits

## Development

### Running in Development Mode

```bash
export FLASK_ENV=development
python app.py
```

### Code Structure

The app is organized into logical functions:
- `get_spotify_client()`: Handles Spotify authentication
- `parse_form_parameters()`: Processes user input
- `generate_ai_content()`: Creates artwork and text with OpenAI
- `find_next_track()`: Implements harmonic mixing algorithm
- `create_spotify_playlist()`: Builds playlist on Spotify

## Deployment

### Deploy to Heroku

1. Create a `Procfile`:
```
web: gunicorn app:app
```

2. Add gunicorn to requirements:
```bash
echo "gunicorn==21.2.0" >> requirements.txt
```

3. Deploy:
```bash
heroku create your-app-name
heroku config:set SPOTIPY_CLIENT_ID=your_id
heroku config:set SPOTIPY_CLIENT_SECRET=your_secret
heroku config:set OPENAI_API_KEY=your_key
heroku config:set FLASK_SECRET_KEY=your_secret
heroku config:set SPOTIPY_REDIRECT_URI=https://your-app-name.herokuapp.com/callback
git push heroku main
```

## Security Notes

- Never commit your `.env` file
- Rotate your API keys regularly
- Use environment variables for all secrets
- The app doesn't store user data or authentication tokens persistently

## Future Enhancements

- [ ] Add support for multiple seed tracks
- [ ] Implement mood-based playlist generation
- [ ] Add tempo ramping (gradually increase/decrease BPM)
- [ ] Support for longer playlists (50+ tracks)
- [ ] Playlist sharing functionality
- [ ] Track preview integration
- [ ] User playlist history
- [ ] Custom art style prompts

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is open source and available for personal use.

## Acknowledgments

- Spotify for their comprehensive Web API
- OpenAI for GPT and DALL-E capabilities
- The DJ community for the Camelot Wheel system
- Spotipy library for simplified Spotify integration

## Author

**Austin Wolff**
- Portfolio: [austintwolff.github.io/portfolio-website](https://austintwolff.github.io/portfolio-website/)
- GitHub: [@austintwolff](https://github.com/austintwolff)
- LinkedIn: [Austin Wolff](https://www.linkedin.com/in/awolff98/)

---

Built with 🎵 by Austin Wolff

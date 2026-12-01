from src.spotify_client import SpotifyClient
from src.album_art import AlbumArt


def main():

    # Retrieve current Spotify playback.
    spotify = SpotifyClient()

    playback = spotify.get_currently_playing()

    if playback is None:
        print("No currently playing track found.")
        return

    print(f"Track: {playback.title}")
    print(f"Artist: {', '.join(playback.artists)}")

    # Download and process album artwork.
    artwork = AlbumArt()

    output_path = artwork.download_and_save(playback.artwork_url)

    print(f"\nArtwork saved to: {output_path}")
    print(f"Image dimensions: {artwork.size}")


if __name__ == "__main__":
    main()

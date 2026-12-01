from src.spotify_client import SpotifyClient
from src.album_art import AlbumArt
from src.matrix_display import MatrixDisplay


def main():

    # Connect to Spotify.
    spotify = SpotifyClient()

    # Get current playback.
    playback = spotify.get_currently_playing()

    if playback is None:
        print("Nothing is currently playing.")
        return

    # Download and process artwork.
    artwork_processor = AlbumArt()

    image = artwork_processor.get_artwork(playback.artwork_url)

    # Initialize Windows preview.
    display = MatrixDisplay(preview=True)

    # Display artwork.
    display.show(image)

    print(f"Displaying: {playback.title}")
    print("Close the preview window to exit.")

    # Keep preview open.
    display.run()


if __name__ == "__main__":
    main()

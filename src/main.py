import argparse
import time

import requests

from src.spotify_client import SpotifyClient
from src.album_art import AlbumArt
from src.matrix_display import MatrixDisplay

# --------------------------------------------------
# Configuration
# --------------------------------------------------

DEFAULT_POLL_INTERVAL = 5


# --------------------------------------------------
# Main application
# --------------------------------------------------


def main():

    parser = argparse.ArgumentParser(description="Spotify Album Art LED Matrix")

    parser.add_argument(
        "--preview",
        action="store_true",
        help="Display artwork in a Windows preview window.",
    )

    parser.add_argument(
        "--poll-interval",
        type=int,
        default=DEFAULT_POLL_INTERVAL,
        help="Seconds between Spotify playback checks.",
    )

    args = parser.parse_args()

    if args.poll_interval < 1:
        parser.error("Poll interval must be at least 1 second.")

    # Initialize application modules.
    print("Starting Spotify Album Art Display...")

    spotify = SpotifyClient()
    artwork_processor = AlbumArt()
    display = MatrixDisplay(preview=args.preview)

    last_track_key = None
    was_no_playback = False

    next_poll = 0

    print("Spotify Album Art Display is running.")
    print(f"Checking Spotify every {args.poll_interval} seconds.")

    try:

        while display.process_events():

            current_time = time.monotonic()

            # Only contact Spotify when it's time to poll.
            if current_time >= next_poll:

                try:

                    playback = spotify.get_currently_playing()

                    if playback is None:

                        if not was_no_playback:
                            print(
                                "No currently playing track. "
                                "Keeping previous artwork."
                            )

                        was_no_playback = True

                    else:

                        was_no_playback = False

                        track_key = (playback.track_id, playback.artwork_url)

                        # Only update artwork when the track changes.
                        if track_key != last_track_key:

                            print(f"\nNew track detected: " f"{playback.title}")

                            print(f"Artist: " f"{', '.join(playback.artists)}")

                            if playback.artwork_url:

                                try:

                                    image = artwork_processor.get_artwork(
                                        playback.artwork_url
                                    )

                                    display.show(image)

                                    last_track_key = track_key

                                    # Save the current processed artwork.
                                    # artwork_processor.save(image)

                                    print("Album artwork updated.")

                                except (
                                    requests.RequestException,
                                    OSError,
                                    ValueError,
                                ) as error:

                                    print(f"Artwork processing failed: {error}")

                                    # Don't update last_track_key.
                                    # This allows another attempt next poll.

                            else:

                                print("This track has no album artwork.")
                                last_track_key = track_key

                except requests.RequestException as error:

                    print(f"Spotify API request failed: {error}")

                except (RuntimeError, ValueError) as error:

                    print(f"Spotify client error: {error}")

                # Schedule the next Spotify check.
                next_poll = time.monotonic() + args.poll_interval

            # Keep Windows preview responsive.
            time.sleep(0.05)

    except KeyboardInterrupt:

        print("\nStopping Spotify Album Art Display...")

    finally:

        display.close()

        print("Display closed.")


if __name__ == "__main__":
    main()

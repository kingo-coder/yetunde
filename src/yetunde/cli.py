import argparse
import asyncio
import inspect
import sys
from typing import List, Optional, Sequence

from .enums import AudioFormat, AudioQuality, VideoFormat, VideoQuality
from .errors import YetundeError
from .interface import audio_download, download, video_download


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yetunde",
        description="Download YouTube audio or video using yt-dlp.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Common options shared by both subcommands
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "-o",
        "--filename",
        default=None,
        help="Output filename template (yt-dlp formatting).",
    )
    common.add_argument(
        "--retries",
        type=int,
        default=3,
        help="Number of download retries (default: 3).",
    )
    common.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Show verbose yt-dlp output.",
    )

    # Audio subcommand
    audio_parser = subparsers.add_parser(
        "audio",
        parents=[common],
        help="Download audio from a URL, list of URLs, playlist, or channel.",
    )
    audio_parser.add_argument(
        "-q",
        "--quality",
        choices=[q.value for q in AudioQuality],
        default=AudioQuality.HIGH.value,
        help=f"Audio quality (default: {AudioQuality.HIGH.value}).",
    )
    audio_parser.add_argument(
        "-f",
        "--format",
        choices=[f.value for f in AudioFormat],
        default=AudioFormat.MP3.value,
        help=f"Audio format (default: {AudioFormat.MP3.value}).",
    )
    audio_parser.add_argument(
        "url",
        nargs="+",
        help="One or more video, playlist, or channel URLs.",
    )

    # Video subcommand
    video_parser = subparsers.add_parser(
        "video",
        parents=[common],
        help="Download video from a URL, list of URLs, playlist, or channel.",
    )
    video_parser.add_argument(
        "-q",
        "--quality",
        choices=[q.value for q in VideoQuality],
        default=VideoQuality.RES_1080P.value,
        help=f"Video quality (default: {VideoQuality.RES_1080P.value}).",
    )
    video_parser.add_argument(
        "-f",
        "--format",
        choices=[f.value for f in VideoFormat],
        default=VideoFormat.MP4.value,
        help=f"Video format (default: {VideoFormat.MP4.value}).",
    )
    video_parser.add_argument(
        "--no-audio",
        action="store_true",
        help="Download video stream only (without audio).",
    )
    video_parser.add_argument(
        "url",
        nargs="+",
        help="One or more video, playlist, or channel URLs.",
    )

    return parser


def _print_result(item: dict) -> bool:
    if item.get("status") == "error":
        print(
            f"Error downloading {item.get('url')}: {item.get('error')}",
            file=sys.stderr,
        )
        return False
    print(f"Downloaded: {item.get('path')} ({item.get('quality')})")
    return True


async def _consume_async_gen(gen) -> bool:
    all_ok = True
    async for item in gen:
        if not _print_result(item):
            all_ok = False
    return all_ok


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    urls: List[str] = args.url
    url_input = urls[0] if len(urls) == 1 else urls
    quiet = not args.verbose

    try:
        if args.command == "audio":
            result = audio_download(
                url_input,
                format=AudioFormat(args.format),
                quality=AudioQuality(args.quality),
                filename=args.filename,
                retries=args.retries,
                quiet=quiet,
            )
        else:
            dl_func = video_download if args.no_audio else download
            result = dl_func(
                url_input,
                format=VideoFormat(args.format),
                quality=VideoQuality(args.quality),
                filename=args.filename,
                retries=args.retries,
                quiet=quiet,
            )

        if inspect.isasyncgen(result):
            ok = asyncio.run(_consume_async_gen(result))
            return 0 if ok else 1

        return 0 if _print_result(result) else 1
    except (YetundeError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

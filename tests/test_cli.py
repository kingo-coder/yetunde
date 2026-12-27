import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from yetunde.cli import main
from yetunde.enums import AudioFormat, AudioQuality, VideoFormat, VideoQuality
from yetunde.errors import YetundeError


class TestYetundeCLI(unittest.TestCase):

    @patch("yetunde.cli.audio_download")
    def test_cli_audio_defaults(self, mock_audio):
        mock_audio.return_value = {
            "quality": "128kbps",
            "path": "/tmp/song.mp3",
            "url": "https://example.com/a",
        }

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = main(["audio", "https://example.com/a"])

        self.assertEqual(code, 0)
        mock_audio.assert_called_once_with(
            "https://example.com/a",
            format=AudioFormat.MP3,
            quality=AudioQuality.HIGH,
            filename=None,
            retries=3,
            quiet=True,
        )
        self.assertIn("/tmp/song.mp3", stdout.getvalue())
        self.assertIn("128kbps", stdout.getvalue())

    @patch("yetunde.cli.audio_download")
    def test_cli_audio_custom_options(self, mock_audio):
        mock_audio.return_value = {
            "quality": "64kbps",
            "path": "/tmp/custom.flac",
            "url": "https://example.com/a",
        }

        code = main([
            "audio",
            "--quality", "low",
            "--format", "flac",
            "-o", "custom.%(ext)s",
            "--retries", "1",
            "--verbose",
            "https://example.com/a",
        ])

        self.assertEqual(code, 0)
        mock_audio.assert_called_once_with(
            "https://example.com/a",
            format=AudioFormat.FLAC,
            quality=AudioQuality.LOW,
            filename="custom.%(ext)s",
            retries=1,
            quiet=False,
        )

    @patch("yetunde.cli.download")
    def test_cli_video_defaults_uses_merged_download(self, mock_download):
        mock_download.return_value = {
            "quality": "1080p",
            "path": "/tmp/vid.mp4",
            "url": "https://example.com/v",
        }

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = main(["video", "--quality", "720p", "--format", "mkv", "https://example.com/v"])

        self.assertEqual(code, 0)
        mock_download.assert_called_once_with(
            "https://example.com/v",
            format=VideoFormat.MKV,
            quality=VideoQuality.RES_720P,
            filename=None,
            retries=3,
            quiet=True,
        )
        self.assertIn("/tmp/vid.mp4", stdout.getvalue())

    @patch("yetunde.cli.video_download")
    def test_cli_video_no_audio_uses_video_download(self, mock_video):
        mock_video.return_value = {
            "quality": "360p",
            "path": "/tmp/silent.webm",
            "url": "https://example.com/v",
        }

        code = main([
            "video",
            "--no-audio",
            "--quality", "360p",
            "--format", "webm",
            "https://example.com/v",
        ])

        self.assertEqual(code, 0)
        mock_video.assert_called_once_with(
            "https://example.com/v",
            format=VideoFormat.WEBM,
            quality=VideoQuality.RES_360P,
            filename=None,
            retries=3,
            quiet=True,
        )

    @patch("yetunde.cli.download")
    def test_cli_async_generator_bulk_and_error(self, mock_download):
        async def fake_gen():
            yield {"quality": "720p", "path": "/tmp/v1.mp4", "url": "https://example.com/1"}
            yield {"status": "error", "url": "https://example.com/2", "error": "Unavailable"}

        mock_download.return_value = fake_gen()

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(["video", "https://example.com/1", "https://example.com/2"])

        self.assertEqual(code, 1)
        mock_download.assert_called_once_with(
            ["https://example.com/1", "https://example.com/2"],
            format=VideoFormat.MP4,
            quality=VideoQuality.RES_1080P,
            filename=None,
            retries=3,
            quiet=True,
        )
        self.assertIn("/tmp/v1.mp4", stdout.getvalue())
        self.assertIn("Unavailable", stderr.getvalue())

    @patch("yetunde.cli.audio_download")
    def test_cli_handles_yetunde_error(self, mock_audio):
        mock_audio.side_effect = YetundeError(
            message="Download failed",
            url="https://example.com/bad",
            error_type="download",
        )

        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code = main(["audio", "https://example.com/bad"])

        self.assertEqual(code, 1)
        self.assertIn("Download failed", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()

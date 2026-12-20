"""Pinned local voice assets. HTTP is confined to the explicit setup command."""

from dataclasses import dataclass
from hashlib import file_digest, sha1
from pathlib import Path

MODELS = Path(__file__).resolve().parents[2] / "models"
WHISPER = "Systran/faster-whisper-base/resolve/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66"
PIPER = "rhasspy/piper-voices/resolve/c6f97394e50f7b497d4c739188a49a0f1b532767"
WHISPER_DIR = MODELS / "faster-whisper-base"
PIPER_DIR = MODELS / "piper"
EN = "en_US-lessac-medium.onnx"
HI = "hi_IN-pratham-medium.onnx"


@dataclass(frozen=True)
class Asset:
    path: Path
    origin: str
    size: int
    digest: str

    def check(self, path):
        if not path.is_file() or path.stat().st_size != self.size:
            return False
        # LFS publishes SHA-256. Small files have Git blob object IDs.
        if len(self.digest) == 64:
            with path.open("rb") as f:
                return file_digest(f, "sha256").hexdigest() == self.digest
        payload = f"blob {self.size}\0".encode() + path.read_bytes()
        return sha1(payload, usedforsecurity=False).hexdigest() == self.digest


ASSETS = {
    "stt": (
        Asset(
            WHISPER_DIR / "config.json", WHISPER, 2309, "867cf1a0fece1394e01d55e287ba2f09a577c046"
        ),
        Asset(
            WHISPER_DIR / "tokenizer.json",
            WHISPER,
            2203239,
            "7818adb6de9fa3064d3ff81226fdd675be1f6344",
        ),
        Asset(
            WHISPER_DIR / "vocabulary.txt",
            WHISPER,
            459861,
            "c9074644d9d1205686f16d411564729461324b75",
        ),
        Asset(
            WHISPER_DIR / "model.bin",
            WHISPER,
            145217532,
            "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9",
        ),
    ),
    "hi": (
        Asset(
            PIPER_DIR / (HI + ".json"),
            PIPER + "/hi/hi_IN/pratham/medium",
            4970,
            "1633bac3c701633fb4111678e5eaa0d3ad176bc7",
        ),
        Asset(
            PIPER_DIR / HI,
            PIPER + "/hi/hi_IN/pratham/medium",
            63516050,
            "169964b0871667f6793416d4b35e97357a68ba1ad01df8580c28048989ee7693",
        ),
    ),
    "en": (
        Asset(
            PIPER_DIR / (EN + ".json"),
            PIPER + "/en/en_US/lessac/medium",
            4885,
            "c67cea2c9a7a6501d89f7b2cdff411bc49e54a28",
        ),
        Asset(
            PIPER_DIR / EN,
            PIPER + "/en/en_US/lessac/medium",
            63201294,
            "5efe09e69902187827af646e1a6e9d269dee769f9877d17b16b1b46eeaaf019f",
        ),
    ),
}


def main():
    import argparse
    import subprocess

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="Download missing pinned files")
    args = parser.parse_args()
    missing = False
    for assets in ASSETS.values():
        for asset in assets:
            path = asset.path
            url = f"https://huggingface.co/{asset.origin}/{path.name}"
            print(f"{url} -> {path} ({asset.size} bytes)", flush=True)
            if args.install and not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                temp = path.with_suffix(path.suffix + ".part")
                subprocess.run(
                    [
                        "curl",
                        "--fail",
                        "--silent",
                        "--show-error",
                        "--location",
                        "--proto",
                        "=https",
                        "--retry",
                        "4",
                        "--retry-all-errors",
                        "--connect-timeout",
                        "30",
                        "--speed-time",
                        "90",
                        "--speed-limit",
                        "64",
                        "--max-filesize",
                        str(asset.size),
                        "--continue-at",
                        "-",
                        "--output",
                        str(temp),
                        url,
                    ],
                    check=True,
                )
                if not asset.check(temp):
                    raise SystemExit(f"Integrity check failed for {temp}")
                temp.rename(path)
            if not path.exists():
                missing = True
                print("Missing")
            elif not asset.check(path):
                raise SystemExit(f"Integrity check failed for {path}")
            else:
                print(f"Verified {asset.digest}", flush=True)
    if missing:
        raise SystemExit("Review the sizes and run with --install for missing files.")


if __name__ == "__main__":
    main()

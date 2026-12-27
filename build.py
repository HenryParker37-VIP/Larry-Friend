"""Offline unsigned APK build for Windows or macOS."""
import os
import subprocess
import tempfile
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
sdk = Path(os.environ["ANDROID_HOME"])
java = Path(os.environ["JAVA_HOME"]) / "bin"
tools = sdk / "build-tools" / "35.0.0"
platform = sdk / "platforms" / "android-35" / "android.jar"
windows = os.name == "nt"


def run(tool, *args):
    if windows:
        tool = tool.with_suffix(".bat" if tool.name == "d8" else ".exe")
    subprocess.run([str(tool), *map(str, args)], check=True)


with tempfile.TemporaryDirectory() as tmp:
    stage = Path(tmp)
    raw = stage / "base.apk"
    output = root / "LarryFriend-unsigned.apk"
    run(java / "javac", "-encoding", "UTF-8", "--release", "8", "-cp", platform,
        "-d", stage, root / "android/MainActivity.java")
    run(tools / "d8", "--lib", platform, "--min-api", "26", "--output", stage,
        *stage.rglob("*.class"))
    run(tools / "aapt2", "link", "-I", platform, "--manifest",
        root / "android/AndroidManifest.xml", "-o", raw)
    with zipfile.ZipFile(raw, "a", zipfile.ZIP_DEFLATED) as apk:
        apk.write(stage / "classes.dex", "classes.dex")
    run(tools / "zipalign", "-f", "4", raw, output)
    run(tools / "zipalign", "-c", "4", output)
    run(tools / "aapt", "dump", "badging", output)

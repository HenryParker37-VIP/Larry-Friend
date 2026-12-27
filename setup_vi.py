"""Trợ lý cục bộ. Chỉ thực hiện từng bước đã được người dùng xác nhận."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(*args):
    subprocess.run(list(map(str, args)), cwd=ROOT, check=True)


def yes(question):
    return input(question + " [gõ CO để đồng ý] ").strip() == "CO"


def find_tool(name):
    candidates = []
    if name == "keytool" and os.getenv("JAVA_HOME"):
        candidates.append(Path(os.environ["JAVA_HOME"]) / "bin/keytool.exe")
    sdk = Path(os.getenv("ANDROID_HOME") or os.getenv("ANDROID_SDK_ROOT") or
               Path(os.environ["LOCALAPPDATA"]) / "Android/Sdk")
    if name == "adb":
        candidates.append(sdk / "platform-tools/adb.exe")
    if name == "apksigner":
        candidates.append(sdk / "build-tools/35.0.0/apksigner.bat")
    if name == "openssl" and os.getenv("ProgramFiles"):
        candidates.append(Path(os.environ["ProgramFiles"]) / "Git/usr/bin/openssl.exe")
    for item in candidates:
        if item.is_file() and item.is_absolute():
            return item
    return shutil.which(name, path=os.environ.get("PATH", ""))


def tool(name):
    result = find_tool(name)
    if not result:
        raise ValueError(f"Thiếu {name}. Xem BAT-DAU.md.")
    return result


def check():
    for name in ("openssl", "keytool", "apksigner", "adb"):
        print(name, find_tool(name) or "chưa tìm thấy")
    run(sys.executable, "-B", "-m", "unittest", "-v")


def certificate(home):
    crt, key = home / "server.crt", home / "server.key"
    if crt.exists() or key.exists():
        raise ValueError("Đã có tệp chứng chỉ hoặc khóa. Không ghi đè.")
    openssl = tool("openssl")
    if not yes("Tạo chứng chỉ USB riêng, hiệu lực 365 ngày? Hãy tự nhập và lưu mật khẩu khóa."):
        return
    home.mkdir(parents=True, exist_ok=True)
    run(openssl, "req", "-x509", "-newkey", "rsa:3072", "-sha256", "-days", "365",
        "-subj", "/CN=LarryFriend", "-addext", "subjectAltName=IP:127.0.0.1",
        "-addext", "basicConstraints=critical,CA:FALSE", "-addext", "extendedKeyUsage=serverAuth",
        "-keyout", key, "-out", crt)
    (home / "Sources").mkdir(exist_ok=True)
    print("Chỉ chép tệp công khai này sang điện thoại bằng cáp USB", crt)


def sign(home):
    signer = tool("apksigner")
    apk = ROOT / "LarryFriend-unsigned.apk"
    if not apk.is_file():
        raise ValueError("Hãy dùng bản ZIP đầy đủ hoặc chạy build.py.")
    store = home / "release.jks"
    out = home / "LarryFriend.apk"
    if not store.exists():
        keytool = tool("keytool")
        if not yes("Tạo khóa ký Android cá nhân? Tự nhập mật khẩu. Giữ khóa để cập nhật sau này."):
            return
        home.mkdir(parents=True, exist_ok=True)
        run(keytool, "-genkeypair", "-keystore", store, "-storetype", "PKCS12", "-alias", "larry",
            "-keyalg", "RSA", "-keysize", "3072", "-validity", "10000", "-dname", "CN=Larry Friend")
    print("SHA-256 APK chưa ký", hashlib.sha256(apk.read_bytes()).hexdigest())
    if not yes("Đã kiểm tra nguồn APK? Ký bản này và thay bản APK đầu ra cũ nếu có?"):
        return
    run(signer, "sign", "--ks", store, "--out", out, apk)
    run(signer, "verify", "--verbose", "--print-certs", out)
    print("Đã kiểm tra chữ ký. Chép APK này sang điện thoại để cài", out)


def usb(remove=False):
    adb = tool("adb")
    cmd = ["--remove", "tcp:18763"] if remove else ["tcp:18763", "tcp:18763"]
    if yes("Gỡ chuyển tiếp USB?" if remove else "Chỉ kết nối một điện thoại tin cậy. Chuyển tiếp USB cổng 18763?"):
        run(adb, "-d", "reverse", *cmd)
        print("Đã gỡ chuyển tiếp." if remove else "Đã chuyển tiếp USB. Hãy mở Larry trên máy tính.")


def start(home):
    import research
    if not all((home / n).is_file() for n in ("server.crt","server.key")):
        raise ValueError("Hãy hoàn tất bước 2 trước.")
    owner = input("Tên của bạn, dùng lại đúng tên mỗi lần mở: ").strip()
    if not owner or len(owner)>60:
        raise ValueError("Tên cần từ 1 đến 60 ký tự.")
    model = input("Tên mô hình Ollama cục bộ đã có, Enter để bỏ qua: ").strip()
    args = [sys.executable, "-B", "server.py", "--owner="+owner]
    if model:
        if not re.fullmatch(r"[a-zA-Z0-9._/:-]{1,100}", model):
            raise ValueError("Tên mô hình không hợp lệ.")
        args.append("--model="+model)
    print("Thư mục tài liệu", home / "Sources")
    sources = input("Tên tệp .txt hoặc URL công khai, phân cách bằng dấu cách. Enter để bỏ qua: ").split()
    if len(sources) > 5 or len(sources) != len(set(sources)):
        raise ValueError("Tối đa 5 nguồn khác nhau.")
    for source in sources:
        args.append("--source="+research.validate(source))
    if sources and model and yes("Cho phép gửi trích đoạn đã giữ tới mô hình cục bộ để viết bản tin hằng ngày?"):
        args.append("--daily-brief")
    if not yes("Mở Larry? Lịch đã duyệt với đúng các nguồn này có thể tiếp tục tự động."):
        return
    print("Nhập mật khẩu khóa nếu được hỏi, rồi nhập mật khẩu phiên riêng từ 20 đến 128 ký tự ASCII không có khoảng trắng.")
    print("Dùng mật khẩu phiên trên điện thoại. Nhấn Ctrl+C để dừng.")
    run(*args)


def main():
    if sys.platform != "win32" or sys.version_info < (3,10):
        sys.exit("Yêu cầu Windows và Python 3.10 trở lên.")
    home = Path(os.environ["LOCALAPPDATA"]) / "LarryFriend"
    print("Larry Friend · Bản thử nghiệm")
    actions = {"1": check, "2": lambda: certificate(home), "3": lambda: sign(home),
               "4": usb, "5": lambda: start(home), "6": lambda: usb(True)}
    while True:
        print("\n1 Kiểm tra máy    2 Tạo chứng chỉ    3 Ký APK\n4 Nối USB         5 Mở Larry         6 Ngắt USB    0 Thoát")
        choice = input("Chọn số: ").strip()
        if choice == "0":
            return
        try:
            if choice in actions:
                actions[choice]()
        except (OSError, ValueError, subprocess.CalledProcessError) as err:
            print("Chưa hoàn tất.", err)


if __name__ == "__main__":
    main()

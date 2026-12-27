# Larry Friend cho Windows và Android

**Bản thử nghiệm 0.3.0.** Larry chạy trên máy Windows của bạn. Điện thoại là màn hình điều khiển. Không dùng Telegram, không dùng tài khoản của người khác. Muốn trò chuyện bằng AI, bạn cần một mô hình Ollama chạy trên chính máy của mình. Không có mô hình vẫn dùng được mục tiêu và tìm tài liệu.

## Cách dễ nhất

1. [Tải gói đầy đủ LarryFriend-Windows-Android.zip](https://github.com/HenryParker37-VIP/Larry-Friend/releases/download/v0.3.0/LarryFriend-Windows-Android.zip). Chọn **Extract All / Giải nén tất cả** vào thư mục riêng. Gói “Source code” của GitHub chỉ có mã nguồn.
2. Mở **PROMPT-AI-VI.txt**. Sao chép toàn bộ nội dung cho trợ lý AI trên máy Windows. Cho AI biết đường dẫn thư mục vừa giải nén. Không đưa mật khẩu, khóa hay dữ liệu riêng vào chat.
3. Để tự làm, nhấp đúp **BAT-DAU.cmd**. Không cần chạy bằng quyền quản trị. Trình hỗ trợ không tự cài phần mềm. Chỉ gõ **CO** nếu đồng ý với thao tác đang hiển thị.

## Cài lần đầu

- **1 · Kiểm tra máy.** Cần Windows, [Python 3.10+](https://www.python.org/downloads/windows/), OpenSSL 1.1.1 trở lên (có thể dùng bản đi kèm [Git for Windows](https://gitforwindows.org/)), [JDK 17](https://adoptium.net/temurin/releases/?version=17) và [Android SDK](https://developer.android.com/studio) với Build-Tools 35.0.0 và Platform-Tools. Điện thoại cần Android 8 trở lên. Nếu thiếu, nhờ AI hướng dẫn cài đúng phần còn thiếu. Không bỏ qua cảnh báo bảo mật. Nếu muốn tự biên dịch, cài thêm SDK Platform 35, đặt JAVA_HOME và ANDROID_HOME rồi chạy `py -3 build.py`.
- **2 · Tạo chứng chỉ.** Tự nhập mật khẩu bảo vệ khóa khi OpenSSL hỏi. Dùng File Explorer mở `%LOCALAPPDATA%\LarryFriend`. Chỉ chép **server.crt** sang thư mục Download của điện thoại. Không cài chứng chỉ vào hệ thống. Không chép **server.key**, **release.jks** hoặc cơ sở dữ liệu.
- **3 · Ký APK.** Kiểm tra mã SHA-256 trong trang phát hành trước khi ký. Tự nhập và lưu mật khẩu khóa ký. Đợi thông báo kiểm tra thành công, rồi chép **LarryFriend.apk** từ thư mục trên sang điện thoại bằng cáp. Mở tệp trên điện thoại để cài nếu bạn tin tưởng nguồn. Nếu phải cấp quyền cài ứng dụng cho trình quản lý tệp, thu hồi sau khi cài. Bản **unsigned** trong ZIP chưa thể cài trực tiếp. Giữ khóa ký để cập nhật về sau.
- **4 · Nối USB.** Dùng cáp dữ liệu và chỉ kết nối một điện thoại. Nếu đồng ý, bật gỡ lỗi USB trong tùy chọn nhà phát triển và xác nhận đúng máy tính của mình. Chọn 4. Không cần mở cổng trên bộ định tuyến.
- **5 · Mở Larry.** Đặt tên, dùng đúng tên đó cho những lần sau. Có thể nhấn Enter bỏ qua mô hình và tài liệu. Muốn dùng AI, chạy [Ollama](https://ollama.com/) ở chế độ cục bộ, tắt chức năng đám mây, dùng `ollama list` để xem mô hình đã có. Nhập đúng tên mô hình. Nếu chưa có, hỏi AI chọn mô hình phù hợp với RAM và dung lượng trống trước khi tải. Giữ cửa sổ Larry mở.
- Nhập mật khẩu bảo vệ khóa khi được hỏi. Tiếp theo tự nhập **mật khẩu phiên** riêng gồm 20–128 ký tự ASCII, không dấu, không khoảng trắng. Mở Larry trên điện thoại, chạm **Choose public certificate**, chọn **server.crt**, nhập mật khẩu phiên rồi chọn **Connect**. Kiểm tra đúng tên mình. Không nhập mật khẩu khóa ký vào ứng dụng.

## Làm quen lần đầu

Sau khi kết nối, chọn tên bạn muốn được gọi, đặt tên cho trợ lý, chọn mục đích, giọng điệu và cách phản hồi khi tâm sự. Ví dụ, chọn “Lắng nghe, chỉ góp ý khi được hỏi” nếu bạn muốn được lắng nghe. Nhấn **Lưu và tiếp tục** hoặc **Bỏ qua**. Bạn có thể sửa hoặc xóa trong **Cách trò chuyện**. Đổi biệt danh không làm thay đổi tên chủ máy ở bước 5.

Tùy chọn được lưu trên PC và gửi cho mô hình cục bộ khi trò chuyện. Mỗi lần nhắn tiếp, ứng dụng gửi kèm câu hỏi trước và tối đa 2.000 ký tự của câu trả lời vừa rồi. Chọn **Trò chuyện mới** để bỏ ngữ cảnh đó. Larry không lưu cuộc trò chuyện vào cơ sở dữ liệu. Mô hình có thể có nhật ký riêng và không phải lúc nào cũng làm đúng ý bạn.

**Nếu đang dùng bản cũ**, hãy dừng máy chủ, sao lưu riêng dữ liệu, dùng mã máy chủ mới và ký APK mới bằng đúng khóa cũ ở bước 3. Giữ chứng chỉ hiện tại và tên chủ máy cũ. Không gỡ ứng dụng hoặc tạo lại khóa. Nếu đang dùng bản tin AI hằng ngày, kiểm tra và duyệt lại phạm vi sau nâng cấp.

## Dùng thử trong vài phút

1. Gõ câu hỏi rồi chọn **Gửi cho…**. Nếu không thấy nút này, mở lại bước 5 với tên mô hình.
2. Để thử nghiên cứu ngoại tuyến, lưu một tệp UTF-8 tên `notes.txt` trong `%LOCALAPPDATA%\LarryFriend\Sources` với câu “Vườn cây cần tưới nước vào sáng sớm để hạn chế bốc hơi.” Nhập `notes.txt` ở bước 5 khi được hỏi về tài liệu.
3. Gõ “Vườn cây”, chọn **Propose goal** rồi **Approve**. Mở **Research & memory**, kiểm tra nguồn trước khi chọn **Enable daily review**. Chờ khoảng 10 giây rồi chọn **Refresh queue**. Chọn **Retain in memory** để giữ hoặc **Dismiss** để bỏ. Dùng **Ask with memory** nếu muốn gửi trích đoạn đã giữ cho mô hình cục bộ. Kết quả AI vẫn cần bạn kiểm tra.
4. Lịch chạy tối đa một lần mỗi 24 giờ khi máy mở, dịch vụ đang chạy và có mục tiêu đang hoạt động. **Pause research** tạm dừng lịch. Chỉ thêm trang HTTPS công khai mà bạn được phép đọc tự động. Trang đó sẽ thấy địa chỉ IP của máy tính.
5. **Disconnect** chỉ ngắt ứng dụng. Nhấn Ctrl+C trên PC để dừng dịch vụ. Mở lại trình hỗ trợ nếu cần, chọn **6** để bỏ chuyển tiếp, thu hồi quyền gỡ lỗi rồi tắt gỡ lỗi USB. Lần sau thường chỉ cần bước 4 và 5. Nếu đổi nguồn phải duyệt lại.

## Dùng khi đi xa

Mặc định cần cáp USB. Ứng dụng không tự hoạt động ngoài mạng. Nếu bạn đã có kết nối SSH riêng, đáng tin cậy tới PC qua VPN, có thể thay bước 4 bằng chuyển tiếp cục bộ trong ứng dụng SSH trên Android. Đầu nghe trên điện thoại là `127.0.0.1:18763`, đích nhìn từ máy Windows là `127.0.0.1:18763`. Xác minh danh tính máy chủ và chỉ cho phép kết nối cục bộ. Không dùng đồng thời USB và đường hầm. PC, Larry, mô hình và đường hầm phải đang chạy. Dừng đường hầm khi xong. Đây là phương án chưa thử trên thiết bị thật. Không công khai cổng Larry hay Ollama, không tắt tường lửa.

## Khi gặp lỗi

- Không kết nối được thì kiểm tra tên chủ máy, chứng chỉ của đúng máy, mật khẩu phiên và cáp. Chạy lại bước 4 sau khi cắm lại. Không bỏ kiểm tra TLS.
- Không thấy kết quả thì xem **Research activity**, kiểm tra mục tiêu đã duyệt và thời điểm quét kế tiếp. Nhấn **Refresh** trước khi gửi lại thao tác bị gián đoạn.
- Chứng chỉ hết hạn sau 365 ngày. Không tự xóa dữ liệu hoặc ghi đè khóa. Nhờ AI hướng dẫn gia hạn và sao lưu riêng trước khi thay đổi.
- Đã thử bằng dữ liệu mẫu trên macOS. Chưa kiểm thử trực tiếp Windows, ký và cài lên điện thoại, USB, TLS, VPN, trang web hay mô hình thật.

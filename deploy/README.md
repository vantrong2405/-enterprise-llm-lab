# deploy

Cài ứng dụng chat và mô hình lên một máy chủ Linux nhỏ (VPS), không cần GPU. Đã làm thật ngày 2026-12-13.

## Có gì trong thư mục này

| File | Làm gì |
|---|---|
| `setup-vps.sh` | Cài lần đầu trên máy chủ: swap, Node, Ollama, mô hình, dịch vụ systemd |
| `push-app.sh` | Build app trên máy này rồi thay bản đang chạy trên máy chủ (giữ bản trước ở `app.old`) |
| `setup-https.sh` | Thêm tên miền và HTTPS bằng Caddy |
| `llm-app.service` | Cấu hình dịch vụ systemd của app |
| `Modelfile.template` | Công thức nạp file `.gguf` vào Ollama; `__GGUF__` được thay bằng đường dẫn file |

Máy chủ không có bản checkout git; code chỉ tới đó qua `push-app.sh`. File mô hình lấy từ HuggingFace, xem [`models/README.md`](../models/README.md).

## Máy đã thử

Máy đã thử: AWS EC2, Amazon Linux 2023, 2 vCPU Xeon (có AVX2), **1,9 GB RAM**, ổ đĩa 20 GB. Chạy mô hình TOMOSIA (Q4_K_M, 397 MB) và app, **không cần card đồ họa**.

## Số đo trên máy đó (đã đo)
- RAM đang dùng khi chạy: **799 MB**, còn trống 959 MB, swap chưa phải dùng. Ollama báo mô hình chiếm 539 MB (giảm từ 894 MB nhờ `num_ctx 1024`).
- Mỗi câu hỏi: 2,0 đến 4,8 giây; **câu đầu tiên 8,7 giây** vì phải nạp mô hình vào bộ nhớ (sau đó mô hình ở lại trong bộ nhớ).
- Một mô hình thì đủ; hai mô hình cùng lúc thì nên nâng lên 4 GB RAM.

## Làm lại (khoảng 10 phút)
1. Trên máy phát triển, đóng gói app (chỉ cần Node trên máy chủ, 64 MB):
   `cd app && NEXT_OUTPUT=standalone NEXT_DIST_DIR=.next-prod DATA_DIR=<đường dẫn tuyệt đối customers/<tên>> npx next build`
   rồi chép `.next-prod/static` vào `.next-prod/standalone/.next-prod/static`.
2. Tải lên `/opt/llm-rnd/`: thư mục `standalone` thành `app/`, thư mục `customers/<tên>` (không cần `results`, `qa_src`), file mô hình `.gguf` (tải từ HuggingFace theo `models/<khách>/<phiên bản>/README.md`) đổi tên `model.gguf`, và thư mục `deploy/`.
3. Trên máy chủ: `sh /opt/llm-rnd/deploy/setup-vps.sh <tên-customer> <tên-mô-hình-ollama> [tên-đăng-nhập]`. Tên mô hình Ollama đặt theo `<khách>-v<số>`, ví dụ `tomosia-vn-v1`.
   Script thêm swap 2 GB, cài Node và Ollama, giữ Ollama ở localhost với một mô hình, tạo mô hình từ file, tạo mật khẩu ngẫu nhiên (in ra một lần, lưu ở `/etc/llm-app.env` chỉ root đọc) và bật app ở `127.0.0.1:3101`.
4. Cho người khác vào (chọn một):
   - **Chỉ mình bạn:** `ssh -i <khóa.pem> -L 8080:127.0.0.1:3101 ec2-user@<IP>` rồi mở http://localhost:8080.
   - **Đường hầm Cloudflare (HTTPS, không cần mở cổng):** chạy `cloudflared tunnel --url http://127.0.0.1:3101` trên máy chủ, ra địa chỉ `https://….trycloudflare.com` (đổi mỗi lần chạy, không bảo đảm thời gian hoạt động).
   - **Mở cổng trên AWS:** thêm quy tắc Security Group cho cổng bạn dùng, kèm reverse proxy; nếu chỉ HTTP thì mật khẩu đi dạng chữ thường.
   - **Tên miền riêng + HTTPS (đã dùng cho bản demo TOMOSIA):**
     1. Route 53 (hoặc nơi quản lý DNS): thêm bản ghi `A`, tên `llm-tms`, giá trị là IP máy chủ, TTL 300.
     2. Security Group: mở thêm TCP 80 và 443 (nguồn `0.0.0.0/0`); giữ 22. Không mở 11434.
     3. Trên máy chủ: `sudo bash deploy/setup-https.sh llm-tms.<tên-miền>`. Script cài Caddy, tự lấy chứng chỉ Let's Encrypt và gia hạn, chuyển http sang https, chuyển tiếp vào `127.0.0.1:3101`.
     4. Đổi tài khoản: sửa `BASIC_AUTH=user:mật-khẩu` trong `/etc/llm-app.env`, rồi `sudo systemctl restart llm-app`.
   - Đã kiểm tra ngày 2026-12-13: https://llm-tms.vantrongdng.id.vn, không đăng nhập thì 401, http chuyển 308 sang https, cổng 11434 đóng với bên ngoài, một câu hỏi thật trả lời trong vài giây.

## Cập nhật app sau khi sửa code
`sh deploy/push-app.sh <customer> <khóa.pem> <user@host>`: build từ thư mục hiện tại, thay bản đang chạy, giữ bản cũ ở `/opt/llm-rnd/app.old` (lùi lại một bước nếu cần). Đăng nhập và mô hình nằm trong `/etc/llm-app.env`, script không đụng tới.

## Bảo mật
- App có đăng nhập (`BASIC_AUTH`) vì nó không tự có; **nên dùng qua HTTPS**.
- Ollama (cổng 11434) chỉ nghe ở localhost, đừng mở ra ngoài.
- Khóa `.pem`, mật khẩu, địa chỉ máy chủ không nằm trong repo.
- Máy loại `t3` tính CPU theo "tín dụng"; chạy nặng liên tục có thể bị tính thêm phí, demo thưa thớt thì không đáng kể.

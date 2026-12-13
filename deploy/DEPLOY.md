# Triển khai demo lên một VPS (đã làm thật ngày 2026-12-13)

Máy đã thử: AWS EC2, Amazon Linux 2023, 2 vCPU Xeon (có AVX2), **1,9 GB RAM**, ổ đĩa 20 GB. Chạy mô hình TOMOSIA (Q4_K_M, 397 MB) và app, **không cần card đồ họa**.

## Số đo trên máy đó (đã đo)
- RAM đang dùng khi chạy: **799 MB**, còn trống 959 MB, swap chưa phải dùng. Ollama báo mô hình chiếm 539 MB (giảm từ 894 MB nhờ `num_ctx 1024`).
- Mỗi câu hỏi: 2,0 đến 4,8 giây; **câu đầu tiên 8,7 giây** vì phải nạp mô hình vào bộ nhớ (sau đó mô hình ở lại trong bộ nhớ).
- Một mô hình thì đủ; hai mô hình cùng lúc thì nên nâng lên 4 GB RAM.

## Làm lại (khoảng 10 phút)
1. Trên máy phát triển, đóng gói app (chỉ cần Node trên máy chủ, 64 MB):
   `cd app && NEXT_OUTPUT=standalone NEXT_DIST_DIR=.next-prod DATA_DIR=<đường dẫn tuyệt đối customers/<tên>> npx next build`
   rồi chép `.next-prod/static` vào `.next-prod/standalone/.next-prod/static`.
2. Tải lên `/opt/llm-rnd/`: thư mục `standalone` thành `app/`, thư mục `customers/<tên>` (không cần `results`, `qa_src`), file mô hình `.gguf` đổi tên `model.gguf`, và thư mục `deploy/`.
3. Trên máy chủ: `sh /opt/llm-rnd/deploy/setup-vps.sh <tên-customer> <tên-mô-hình-ollama> [tên-đăng-nhập]`.
   Script thêm swap 2 GB, cài Node và Ollama, giữ Ollama ở localhost với một mô hình, tạo mô hình từ file, tạo mật khẩu ngẫu nhiên (in ra một lần, lưu ở `/etc/llm-app.env` chỉ root đọc) và bật app ở `127.0.0.1:3101`.
4. Cho người khác vào (chọn một):
   - **Chỉ mình bạn:** `ssh -i <khóa.pem> -L 8080:127.0.0.1:3101 ec2-user@<IP>` rồi mở http://localhost:8080.
   - **Đường hầm Cloudflare (HTTPS, không cần mở cổng):** chạy `cloudflared tunnel --url http://127.0.0.1:3101` trên máy chủ, ra địa chỉ `https://….trycloudflare.com` (đổi mỗi lần chạy, không bảo đảm thời gian hoạt động).
   - **Mở cổng trên AWS:** thêm quy tắc Security Group cho cổng bạn dùng, kèm reverse proxy; nếu chỉ HTTP thì mật khẩu đi dạng chữ thường.

## Bảo mật
- App có đăng nhập (`BASIC_AUTH`) vì nó không tự có; **nên dùng qua HTTPS**.
- Ollama (cổng 11434) chỉ nghe ở localhost, đừng mở ra ngoài.
- Khóa `.pem`, mật khẩu, địa chỉ máy chủ không nằm trong repo.
- Máy loại `t3` tính CPU theo "tín dụng"; chạy nặng liên tục có thể bị tính thêm phí, demo thưa thớt thì không đáng kể.

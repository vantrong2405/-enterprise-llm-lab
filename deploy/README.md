# deploy

Đưa ứng dụng chat và mô hình lên một máy chủ Linux nhỏ (VPS), không cần GPU. Máy chủ đã dựng thật ngày 2026-12-13. Từ đó chỉ còn việc cập nhật app và đổi mô hình.

| File | Làm gì |
|---|---|
| `push-app.sh` | Build app trên máy này rồi thay bản đang chạy trên máy chủ. Giữ bản trước ở `/opt/llm-rnd/app.old` |
| `Modelfile.template` | Công thức nạp file `.gguf` vào Ollama. `__GGUF__` được thay bằng đường dẫn file. Cũng dùng cho thử nghiệm ở máy này |

Máy chủ không có bản checkout git, code chỉ tới đó qua `push-app.sh`. File mô hình lấy từ HuggingFace, xem [`models/README.md`](../models/README.md).

## Máy đang chạy
AWS EC2, Amazon Linux 2023, 2 vCPU Xeon (có AVX2), **1,9 GB RAM**, ổ đĩa 20 GB. Chạy mô hình TOMOSIA v3 (Q4_K_M, 397 MB, tên Ollama `tomosia-vn-v3`) và app, không cần card đồ họa.

Số đo trên máy đó:
- RAM đang dùng: **799 MB**, còn trống 959 MB, swap chưa phải dùng. Ollama báo mô hình chiếm 539 MB (giảm từ 894 MB nhờ `num_ctx 1024`).
- Mỗi câu hỏi 2,0 đến 4,8 giây. **Câu đầu tiên 8,7 giây** vì phải nạp mô hình vào bộ nhớ, sau đó mô hình ở lại trong bộ nhớ.
- Một mô hình thì đủ. Hai mô hình cùng lúc thì nên nâng lên 4 GB RAM.

## Cập nhật app sau khi sửa code
```sh
sh deploy/push-app.sh <khách> <khóa.pem> <user@host>
```
Script build từ thư mục hiện tại, thay bản đang chạy, rồi khởi động lại dịch vụ. Đăng nhập và tên mô hình nằm trong `/etc/llm-app.env` trên máy chủ, script không đụng tới. Muốn lùi một bước: đổi `app.old` về `app` rồi `sudo systemctl restart llm-app`.

## Đổi mô hình
1. Tải file `.gguf` từ HuggingFace theo README của phiên bản trong `models/`, chép lên máy chủ.
2. Tạo mô hình Ollama với tên theo `<khách>-v<số>`, ví dụ `tomosia-vn-v2`:
   `sed "s|__GGUF__|<đường dẫn .gguf>|" deploy/Modelfile.template > /tmp/Modelfile && ollama create tomosia-vn-v2 -f /tmp/Modelfile`
3. Sửa `OLLAMA_MODEL=tomosia-vn-v2` trong `/etc/llm-app.env`, rồi `sudo systemctl restart llm-app`.
4. Giữ mô hình cũ trong Ollama và ghi lại giá trị `OLLAMA_MODEL` cũ để quay lại.

Đang chạy: `tomosia-vn-v3` (seed 2026, đổi ngày 2026-12-16, chạy thử POC, chưa qua cổng phát hành). **v2 đã bị xóa khỏi máy chủ** theo yêu cầu (file `.gguf` v2 vẫn còn trên Hugging Face, tải lại theo `models/tomosia-vn/v2-qwen3-0.6b/README.md` rồi `ollama create tomosia-vn-v2`). Mô hình cũ `llm-rnd-tomosia-q4km` (v1) vẫn nạp trong Ollama. Quay lại v1: đặt `OLLAMA_MODEL=llm-rnd-tomosia-q4km` trong `/etc/llm-app.env`, rồi `sudo systemctl restart llm-app`. Bản sao file cấu hình trước khi đổi sang v3: `/etc/llm-app.env.bak-v2`; trước khi đổi sang v2: `/etc/llm-app.env.bak-v1`.

## Máy chủ được cài đặt thế nào
Phần cài một lần (swap, Node, Ollama, dịch vụ, HTTPS) đã làm xong nên không còn script trong repo. Muốn dựng máy mới thì lấy lại từ lịch sử git: `git show 68c8ab0:deploy/setup-vps.sh`, `setup-https.sh` và `llm-app.service` cùng thư mục. Các thiết lập quan trọng:
- Swap 2 GB, `vm.swappiness=20`.
- Ollama chỉ nghe `127.0.0.1:11434`, `OLLAMA_KEEP_ALIVE=-1`, `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`.
- App là dịch vụ systemd `llm-app`, chạy `node server.js` ở `127.0.0.1:3101`, giới hạn `MemoryMax=700M`, cấu hình ở `/etc/llm-app.env` (`DATA_DIR`, `OLLAMA_URL`, `OLLAMA_MODEL`, `BASIC_AUTH`), chỉ root đọc.
- Tệp trên máy chủ nằm trong `/opt/llm-rnd/`: `app/`, `customers/<khách>/` (không cần `results`, `qa_src`), `model.gguf`.

## Cho người khác vào
Chọn một cách:
- **Chỉ mình bạn:** `ssh -i <khóa.pem> -L 8080:127.0.0.1:3101 ec2-user@<IP>` rồi mở http://localhost:8080.
- **Đường hầm Cloudflare (HTTPS, không cần mở cổng):** `cloudflared tunnel --url http://127.0.0.1:3101` trên máy chủ, ra địa chỉ `https://….trycloudflare.com` (đổi mỗi lần chạy, không bảo đảm thời gian hoạt động).
- **Tên miền riêng + HTTPS (đang dùng cho bản demo TOMOSIA):** thêm bản ghi DNS `A` trỏ `llm-tms.<tên-miền>` về IP máy chủ, mở TCP 80 và 443 trên Security Group (giữ 22, không mở 11434), rồi cài Caddy làm reverse proxy vào `127.0.0.1:3101` với `flush_interval -1` để các sự kiện tiến độ không bị giữ lại. Caddy tự lấy và gia hạn chứng chỉ Let's Encrypt.
- Đã kiểm tra ngày 2026-12-13: không đăng nhập thì 401, http chuyển 308 sang https, cổng 11434 đóng với bên ngoài, một câu hỏi thật trả lời trong vài giây.

Đổi tài khoản đăng nhập: sửa `BASIC_AUTH=user:mật-khẩu` trong `/etc/llm-app.env`, rồi `sudo systemctl restart llm-app`.

## Bảo mật
- App có đăng nhập (`BASIC_AUTH`) vì nó không tự có. **Nên dùng qua HTTPS.**
- Ollama (cổng 11434) chỉ nghe ở localhost, đừng mở ra ngoài.
- Khóa `.pem`, mật khẩu, địa chỉ máy chủ không nằm trong repo.
- Máy loại `t3` tính CPU theo "tín dụng". Chạy nặng liên tục có thể bị tính thêm phí, demo thưa thớt thì không đáng kể.

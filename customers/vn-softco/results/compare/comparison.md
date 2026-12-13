| Phiên bản | Dung lượng (MB) | Tốc độ (từ/giây, CPU) | Đúng (câu trong đề) | Từ chối đúng | Trò chuyện ổn |
|---|---|---|---|---|---|
| Kaggle `base` (đo trên GPU, chưa nén) | - | - | 4/77 | 0/11 | 22/22 |
| Kaggle `e16` (đo trên GPU, chưa nén) | - | - | 62/77 | 3/11 | 20/22 |
| Kaggle `e24` (đo trên GPU, chưa nén) | - | - | 62/77 | 2/11 | 20/22 |
| Kaggle `e8` (đo trên GPU, chưa nén) | - | - | 60/77 | 5/11 | 20/22 |
| 16 bit (FP16) qua Ollama | 1198 | 10.6 | 62/77 | 2/11 | 20/22 |
| Q8_0 (≈ INT8) qua Ollama | 639 | 15.7 | 63/77 | 3/11 | 19/22 |
| Q4_K_M (≈ INT4) qua Ollama | 397 | 24.2 | 61/77 | 2/11 | 21/22 |
| Q2_K (≈ 2 bit) qua Ollama | 296 | 25.5 | 3/77 | 0/11 | 19/22 |

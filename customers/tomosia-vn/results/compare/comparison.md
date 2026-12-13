| Phiên bản | Dung lượng (MB) | Tốc độ (từ/giây, CPU) | Đúng (câu trong đề) | Từ chối đúng | Trò chuyện ổn |
|---|---|---|---|---|---|
| Kaggle `base` (đo trên GPU, chưa nén) | - | - | 7/94 | 0/5 | 16/18 |
| Kaggle `e16` (đo trên GPU, chưa nén) | - | - | 76/94 | 0/5 | 16/18 |
| Kaggle `e24` (đo trên GPU, chưa nén) | - | - | 83/94 | 1/5 | 12/18 |
| Kaggle `e8` (đo trên GPU, chưa nén) | - | - | 76/94 | 2/5 | 16/18 |
| 16 bit (FP16) qua Ollama | 1198 | 12.6 | 83/94 | 1/5 | 12/18 |
| Q8_0 (≈ INT8) qua Ollama | 639 | 21.0 | 83/94 | 1/5 | 12/18 |
| Q4_K_M (≈ INT4) qua Ollama | 397 | 29.9 | 81/94 | 1/5 | 11/18 |
| Q2_K (≈ 2 bit) qua Ollama | 296 | 32.1 | 4/94 | 0/5 | 7/18 |

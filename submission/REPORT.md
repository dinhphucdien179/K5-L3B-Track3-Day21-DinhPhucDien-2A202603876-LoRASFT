# LAB 21 · Báo cáo

Nhóm: Đinh Phúc Diên (2A202603876, làm cá nhân) · Máy: Colab T4 (kernel Colab mở từ VS Code) · Adapter: live do em tự train (`adapters/n21-lora`)
Đường: LogiX · Model: Qwen/Qwen3-0.6B
Repo: K5-L3B-Track3-Day21-DinhPhucDien-2A202603876-LoRASFT · Thành viên và đóng góp: xem `TEAM.md`
Link adapter / GGUF: [Google Drive `lab21-n21`](https://drive.google.com/drive/folders/1JJGJVrdFpyhiBpGzX1PEGlTgcJnB2eAz?usp=sharing) (`adapters/n21-lora/`, `gguf/n21-{f16,Q8_0,Q4_K_M}.gguf`) · Công cụ AI đã dùng: Claude Code (Claude Opus 5.5) để viết notebook Colab và `steps/bonus_eval.py`, đọc lỗi khi chạy, viết nháp phần chữ; mọi con số chép từ `results/`

## 1 · Mask audit
Ở dòng A-0002 (quyết định 3/4), chỉ tool call `assign_vehicle` cùng `<|im_end|>` cuối mang loss, tức 37/1194 token (3.1%); system prompt, câu người dùng, hai tool call trước và mọi tool result trong `<tool_response>` chỉ là context. Tool result bị loại vì đó là dữ liệu database trả về, train lên nó là dạy model tự bịa kết quả tool thay vì gọi tool thật. Prompt lúc inference là prefix của text train, còn render cả trajectory trong một dòng thì chỉ lượt cuối (1/4) đúng prefix, nên mỗi quyết định được tách thành một dòng (`results/mask_audit.json`).

## 2 · Train
Config: LoRA r = 16, α = 32, all-linear (q/k/v/o/gate/up/down), lr 2e-4 (cosine, warmup 10), 1 epoch, effective batch 8, max_length 1536, seed 21, fp16 trên T4; 10 092 544 tham số train · rows: 1040 · thời gian: 13.2 phút.
Dữ liệu đi qua phễu 1058 trajectory → 782 PASS → 727 sau khử trùng → 1040 dòng tool (mỗi quyết định một dòng, 3.08% token mang loss); mọi dòng đến từ task train và `assert_no_leak` chặn task dev. Loss giảm từ 0.646 (step 5) xuống 0.0036 (step 130) chỉ cho thấy model đã khớp các quyết định trong dữ liệu train; nó không nói model có đi hết chuỗi tool trên task dev mà checker chấm bằng state cuối hay không, nên em không dùng loss để kết luận mà để bước 3 trả lời (số: `results/train_meta.json`).

## 3 · Base vs adapted trên cùng dev task / benchmark item IDs (k = 3)

| | prompt | pass^k | tokens / solved |
|---|---|---|---|
| base (prompt tốt nhất) | few | 0.25 | 14207 |
| adapted | zero | 0.95 | 3456 |
| regression: contract còn lại | base → adapted | 0.1667 → 0.2333 | |

Kết luận: Trên cùng 60 dev task tool (k = 3), adapted chạy prompt zero đạt pass^k 0.95, còn base dù dùng prompt tốt nhất của nó (few, 4 ví dụ) chỉ đạt 0.25 (zero-shot 0.07), nên ở contract được train thì fine-tune thắng prompt mạnh nhất. Base hỏng chủ yếu vì không làm hết việc: trả lời mà không đổi xe, không huỷ lô, không mở ticket, hoặc trả lời khi chưa gọi `get_shipment`; adapted chỉ hỏng 5/180 lượt. Token cho mỗi task giải được giảm từ 14207 xuống 3456 vì prompt không còn ví dụ (1054 so với 1917 token mỗi call) và ít lượt hỏng phải trả tiền. Contract SQL không được train cũng không bị hỏng: cùng prompt few, pass^k từ 0.1667 lên 0.2333, chủ yếu vì tỉ lệ đúng một khối ```sql``` tăng từ 0.67 lên 0.99, nhưng +0.0666 chỉ là 4 task trên một seed nên em không coi đó là cải thiện chắc chắn. Đổi lại là 13.2 phút GPU, một adapter phải mang theo khi phục vụ, và adapter chỉ được đo trên 6 loại việc của LogiX.

## 4 · Export
| file | MB | pass^k |
|---|---|---|
| trước export (HF) | — | 0.9333 |
| n21-f16.gguf | 1198.2 | 0.9667 |
| n21-Q8_0.gguf | 639.4 | 0.9667 |
| n21-Q4_K_M.gguf | 396.7 | 0.9667 |

Ba file GGUF chạy lại 30 dev task tool đầu (k = 3) qua llama-server `--jinja` trên GPU đều đạt pass^k 0.9667, còn adapter HF trên đúng 30 task đó đạt 0.9333; chênh 1 task và llama.cpp lấy mẫu khác HF, nên em kết luận export không làm mất điểm, kể cả bản Q4_K_M 396.7 MB. Chat template nằm trong GGUF (`template_in_gguf: true`) và mọi dòng chấm trên cùng task IDs (`same_task_ids: true`).

## 5 · Điều em chưa chắc
Mỗi contract chỉ có 60 dev task, k = 3 và một seed, nên một task bằng 1.67 điểm pass^k; regression SQL +0.0666 (4 task) và chênh export 0.9333 → 0.9667 (1 task) nằm trong mức nhiễu đó. Eval chạy `--batch 8` vì batch 16 bị OOM trên T4 ở base·tool·few; base và adapted cùng batch, nhưng batch quyết định seed của từng chunk nên chạy lại với batch khác sẽ ra lượt cụ thể khác. Em tắt hub kernels (`USE_HUB_KERNELS=NO`) vì transformers 5.26 tự tải kernel rotary từ Hub lúc train và lỗi ở chế độ offline, nên train, eval và merge đều chạy cùng đường PyTorch thuần. Mask audit chạy ở máy local nhưng cùng snapshot Qwen3-0.6B với Colab (sha256 tokenizer khớp). Base chỉ được thử zero và few (không many-shot), nên "prompt tốt nhất" là tốt nhất trong hai mode này. Dòng "trước export" trong `export.json` được script tính lại pass^k trên 30 task nhưng giữ số token của run 60 task, nên em không so token ở §4. Task dev là lô và cách viết mới nhưng cùng 6 family với train, nên kết quả chưa nói gì về yêu cầu ngoài 6 loại việc này.

## 6 · Bonus
Mỗi thí nghiệm đổi một thứ so với cấu hình chính. Hai adapter bonus được chấm bằng `steps/bonus_eval.py`: dùng lại các run base của bước 3 (cùng 60 dev task, k = 3, batch 8; script assert cùng task IDs, k, temperature), chỉ chạy thêm base·sql·zero. Số lấy từ `results/bonus/`.

**`--no-template-kwargs`** (cùng 30 task, k = 3, file GGUF dựng lại có sha256 giống bước 4, chỉ không gửi `enable_thinking=false`)

| file | pass^k có gửi | pass^k không gửi | format không gửi |
|---|---|---|---|
| n21-f16.gguf | 0.9667 | 0.2 | 0.8759 |
| n21-Q4_K_M.gguf | 0.9667 | 0.2333 | 0.929 |

Chỉ bỏ một công tắc template mà pass^k rơi từ 0.9667 xuống 0.2. Không có `enable_thinking=false` thì template Qwen3 trong GGUF không viết khối `<think>` rỗng vào cuối prompt, nên prompt lúc chạy không còn là prefix của text lúc train (dòng train nào cũng có khối rỗng đó ngay trước quyết định) và model quay về chế độ suy nghĩ. Lỗi nhiều nhất là "không có câu trả lời cuối" (48/90 lượt với f16, 43 lượt trong số đó dừng ngay ở call đầu), và completion token trung bình mỗi lượt tăng từ 91.9 lên 213.2 (tính từ `trials`): model tiêu ngân sách 160 token mỗi call vào suy nghĩ nên không kịp gọi tool hay trả lời. Cùng weights mà template lệch là thành model khác, và không có lỗi nào báo ra.

**`--contracts tool sql`** (cùng cấu hình, 1407 dòng = 1040 tool + 367 SQL, 16.4 phút)

| contract (adapted chạy zero) | base (prompt tốt nhất) | adapter chỉ tool | adapter tool + sql |
|---|---|---|---|
| tool | 0.25 (few) | 0.95 | 0.9667 |
| sql | 0.1667 (few; zero = 0.0) | 0.2333 (prompt few) | 0.9667 |

Train thêm SQL đưa SQL zero-shot từ 0.1667 lên 0.9667 (token mỗi task giải được 1816 → 297), còn tool không bị kéo xuống (0.9667 so với 0.95, chênh 1 task). Nhưng khi cả hai contract LogiX đều đã được train thì không còn thứ gì "chưa train" trong LogiX để đo regression: so SQL trước và sau lúc này là đo cải thiện chứ không phải regression. Muốn đo regression phải dùng một benchmark nằm ngoài dữ liệu train, ví dụ một bộ hỏi đáp hay chat chung đưa vào bằng `--regress <benchmark>` như đường tự do; em chưa chạy phần đó, nên điều em đo được chỉ là hai contract không giẫm lên nhau. Adapter này chạy SQL với prompt few lại thấp hơn zero (0.8333 so với 0.9667), có lẽ vì lúc train nó chỉ thấy prompt zero.

**`--target q_proj,v_proj`** r = 70 so với all-linear r = 16 (α 32, lr 2e-4 giữ nguyên)

| | tham số train | pass^k tool | tokens / solved | regression SQL (few) | train |
|---|---|---|---|---|---|
| all-linear r = 16 | 10 092 544 | 0.95 | 3456 | 0.1667 → 0.2333 | 13.2 phút |
| q_proj,v_proj r = 70 | 10 035 200 | 0.9 | 3573 | 0.1667 → 0.1667 | 10.9 phút |

Ở gần cùng số tham số (lệch 0.57%), LoRA chỉ gắn vào attention đạt pass^k 0.9, thấp hơn all-linear 0.95, cùng chiều với "LoRA Without Regret": gắn LoRA vào cả MLP tốt hơn chỉ attention, kể cả khi đã nâng rank cho bằng số tham số. Chênh 0.05 chỉ là 3 task trên một seed nên em coi đây là dấu hiệu, chưa phải kết luận. Bản q,v cũng ít làm đổi hành vi ngoài contract được train hơn: format SQL chỉ lên 0.78 (all-linear lên 0.99) và pass^k SQL đứng yên.

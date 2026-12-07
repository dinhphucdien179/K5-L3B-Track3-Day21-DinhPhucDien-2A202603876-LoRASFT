# Mask audit · A-0002 · decision 3/4

Người dùng: Lo lx-0260 bi tre, doi sang xe khac phu hop giup toi.

## Phần được tính loss (37 / 1194 token)

```text
<tool_call>
{"name": "assign_vehicle", "arguments": {"shipment_id": "LX-0260", "vehicle_id": "XL-89"}}
</tool_call><|im_end|>
```

## Phần bị loại khỏi loss (trích)

```text
"customer_id": "C-002", "origin_hub": "CT1", "dest_city": "Cần Thơ", "status": "in_transit", "cold_chain": 0, "weight_kg": 1800, "promised_date": "2027-03-13", "vehicle_id": "XL-90"}
</tool_response><|im_end|>
<|im_start|>assistant
<tool_call>
{"name": "find_vehicles", "arguments": {"hub": "CT1", "vehicle_type": "truck", "min_capacity_kg": 1800}}
</tool_call><|im_end|>
<|im_start|>user
<tool_response>
[{"vehicle_id": "XL-89", "type": "truck", "capacity_kg": 3000}, {"vehicle_id": "XL-87", "type": "truck", "capacity_kg": 5000}]
</tool_response><|im_end|>
<|im_start|>assistant
<think>

</think>


```

| Kiểm tra | Kết quả |
|---|---|
| Tool result có bị tính loss không | False |
| Prompt lúc inference là prefix của text training | True |
| Số token supervised theo mode | {'decision': 37, 'all-assistant': 106, 'everything': 1194} |
| Render cả trajectory: số lượt có prefix đúng | 1/4 |

## Nhận xét của bạn

Ở dòng mẫu A-0002 (quyết định 3/4, đổi xe cho lô LX-0260), chỉ có tool call `assign_vehicle` cùng token `<|im_end|>` ở cuối được tính loss, tức 37 trên 1194 token, khoảng 3.1%. Mọi thứ đứng trước nó đều chỉ là context: system prompt chứa luật và schema của 6 tool, câu của người dùng, hai quyết định trước (`get_shipment`, `find_vehicles`) và các kết quả tool mà template Qwen3 đặt trong lượt `user` với thẻ `<tool_response>`. Em loại tool result khỏi loss vì đó là dữ liệu database trả về, không phải thứ model phải tự viết: model cần đọc nó (chọn XL-89 vì là truck 3000 kg, đủ tải cho lô 1800 kg) nhưng nếu bị train để viết ra nó thì model sẽ học cách tự bịa kết quả tool thay vì gọi tool rồi chờ kết quả thật. Nếu dùng mode `everything` thì cả 1194 token đều mang loss, kể cả tool result và phần prompt lặp lại ở mọi dòng, nên 37 token quyết định chỉ còn khoảng 3% tín hiệu và model chủ yếu học chép lại prompt. Script cũng cho thấy prompt lúc inference là prefix của text lúc train, còn nếu render cả trajectory trong một dòng thì chỉ lượt cuối (1/4) có prefix đúng vì template chỉ thêm khối `<think>` rỗng ở lượt assistant cuối, nên việc tách mỗi quyết định thành một dòng là cần thiết.

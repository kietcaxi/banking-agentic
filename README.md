# Banking Agentic Workflow (Project 3 – NLP Industry)

> Multi-node AI agentic workflow xử lý yêu cầu khách hàng ngân hàng.
>
> **Pipeline 6 nodes**: Intent → Priority → Policy → Draft → Validation → Router.
>
> - **LLM sinh draft**: `gpt-oss:20b` chạy bằng Ollama trên Google Colab, expose qua Pinggy.
> - **Intent classifier**: model fine-tuned từ Lab 2 (Qwen2.5-1.5B + LoRA, 10 banking intents,
>   accuracy ≈ 98.7% trên test set), cũng chạy trên Colab và bọc bằng FastAPI.
> - **Orchestrator FastAPI**: chạy ở máy local, không cần GPU.

---

## 1. Mục tiêu

Đáp ứng đầy đủ yêu cầu Lab 3:

| Yêu cầu PDF | File chịu trách nhiệm |
|---|---|
| Intent Detection Node *(bắt buộc — dùng model Lab 2)* | `app/nodes/intent_node.py` |
| Priority / Risk Detection | `app/nodes/priority_node.py` |
| Policy Retrieval | `app/nodes/policy_node.py` + `app/data/policies.py` |
| Response Drafting (LLM) | `app/nodes/draft_node.py` (gpt-oss-20b) |
| Validation | `app/nodes/validation_node.py` |
| Escalation / Routing | `app/nodes/router_node.py` |
| Orchestrator | `app/agent/orchestrator.py` |
| FastAPI server | `app/main.py` + `run.py` |
| Ví dụ test | `examples/sample_requests.json` |

## 2. Kiến trúc tổng thể

Hệ thống chạy theo mô hình **3 thành phần rời** vì mỗi model AI cần GPU riêng (Colab Free
giới hạn 1 GPU/tài khoản):

```
   ┌────────────────────────────────┐         ┌────────────────────────────────┐
   │  Colab #1 (tài khoản A)        				│         │  Colab #2 (tài khoản B)        			 │
   │  Notebook: Ollama-Pinggy.ipynb 				│         │  Notebook: Intent-server.ipynb 			 │
   │                                				│         │                                			 │
   │  • ollama serve (port 11434)   				│         │  • Lab 2 model (Unsloth/LoRA)  			 │
   │  • gpt-oss:20b                 				│         │  • FastAPI /predict (port 8000)			 │
   │  • Pinggy SSH tunnel           				│         │  • Pinggy SSH tunnel           			 │
   └─────────────┬──────────────────┘         └────────────────┬───────────────┘
                 │ HTTPS /api/chat                             │ HTTPS /predict
                 ▼                                             ▼
   ┌──────────────────────────────────────────────────────────────────────────┐
   │  Máy local (không cần GPU)                                               │
   │  python run.py  →  FastAPI ở http://localhost:8080                       │
   │                                                                          │
   │  POST /process                                                           │
   │  └── orchestrator.BankingAgent.run(message)                              │
   │      ├─[1]─► Intent     (HTTP → Colab #2)                                │
   │      ├─[2]─► Priority   (rule-based: keywords + intent risk table)       │
   │      ├─[3]─► Policy     (lookup `policies.py` theo intent)               │
   │      ├─[4]─► Draft      (HTTP → Colab #1, ép JSON output)                │
   │      ├─[5]─► Validation (length + grounding + intent confidence)         │
   │      └─[6]─► Router     → send_reply | ask_for_info | escalate           │
   └──────────────────────────────────────────────────────────────────────────┘
```

Cả hai mô hình GPU chạy trên Colab và được expose ra public URL bằng **Pinggy**
(SSH reverse tunnel miễn phí). App FastAPI ở local chỉ orchestrate qua HTTP.

## 3. Cấu trúc mã nguồn

```
banking-agentic/
├── README.md
├── requirements.txt
├── .env
├── run.py                       # entrypoint — chạy uvicorn
├── test_pipeline.py             # CLI để chạy nhanh các sample
├── .env.example                 # mẫu biến môi trường
├── .gitignore                   # bỏ qua .env, __pycache__
├── app/
│   ├── main.py                  # FastAPI app + endpoints /process /health /examples
│   ├── core/
│   │   ├── settings.py          # Settings (URL Pinggy, model, ngưỡng…) load từ .env
│   │   └── schemas.py           # Pydantic schemas (request, response, node outputs, trace)
│   ├── data/
│   │   └── policies.py          # FAQ/policy dummy theo từng intent của Lab 2
│   ├── clients/
│   │   ├── base.py              # interface LLM client (BaseLLMClient)
│   │   └── ollama_client.py     # HTTP client → Ollama (`/api/chat` + ép JSON)
│   ├── nodes/
│   │   ├── intent_node.py       # Lab 2 model — mode remote (HTTP) hoặc local (Unsloth)
│   │   ├── priority_node.py     # rule-based: từ khoá rủi ro + intent risk table
│   │   ├── policy_node.py       # tra cứu policy theo intent
│   │   ├── draft_node.py        # gọi gpt-oss-20b sinh JSON {draft, missing, action}
│   │   ├── validation_node.py   # confidence + length + grounding (4-gram check)
│   │   └── router_node.py       # quyết định: send / ask / escalate
│   └── agent/
│       └── orchestrator.py      # gọi 6 node theo thứ tự + collect trace timing
├── examples/
│   └── sample_requests.json     # 10 message mẫu, đa dạng intent
└── colab/
    ├── Ollama-Pinggy.ipynb      # Notebook do giảng viên cấp, dùng cho Colab #1
    └── Intent-server.ipynb      # Notebook tự viết, dùng cho Colab #2
```

## 4. Hướng dẫn chạy (đầy đủ, từng bước)

### 4.1. Yêu cầu

- Python **3.10+** trên máy local
- 2 tài khoản Google (vì Colab Free chỉ cho 1 GPU/tài khoản, ta cần 2 GPU đồng thời)
- File `banking-intent-unsloth.zip` (output Lab 2)

### 4.2. Bước 1 — Dựng Ollama gpt-oss-20b trên Colab #1

1. Mở [colab.research.google.com](https://colab.research.google.com) → đăng nhập **tài khoản A**.
2. Upload notebook `colab/Ollama-Pinggy.ipynb`.
3. **Runtime → Change runtime type → T4 GPU → Save**.
4. Chạy **Cell 1** (cài Ollama, khởi động `ollama serve` ở thread nền) — ~1 phút.
5. Chạy **Cell 2** (`!ollama pull gpt-oss:20b` + curl test) — **5–10 phút** vì model ~13GB.
6. Mở **Terminal** trong Colab (icon ở góc dưới-trái), chạy:
   ```bash
   ssh -p 443 -o StrictHostKeyChecking=no -o ServerAliveInterval=30 \
       -R0:localhost:11434 a.pinggy.io
   ```
   Khi nó hỏi `Are you sure you want to continue connecting (yes/no)?` → gõ `yes` + Enter.
7. Copy URL HTTPS hiện ra (dạng `https://xxxxx-xx-xx-xx.run.pinggy-free.link`). **Đừng tắt
   terminal**.
8. Test cell cuối trong notebook — sửa biến `url` thành URL Pinggy + `/api/chat` →
   nếu thấy câu tiếng Việt giải thích AI là gì → tunnel hoạt động.

### 4.3. Bước 2 — Dựng Intent Server trên Colab #2

> Cần **tài khoản Google thứ 2** (vì Colab #1 đang giữ GPU duy nhất của tài khoản A).
> Mở cửa sổ InPrivate / Incognito (Ctrl+Shift+N) hoặc browser profile khác.

1. Vào Colab bằng **tài khoản B** → File → New notebook (đặt tên `Intent-server.ipynb`).
2. **Runtime → Change runtime type → T4 GPU → Save**.
3. Upload file `banking-intent-unsloth.zip` vào panel **Files** (sidebar trái).
4. Chạy lần lượt 5 cell trong notebook:

   **Cell 1 — Cài deps** (~3 phút):
   ```python
   !pip install -q unsloth
   !pip install -q --upgrade --no-deps "trl<0.9.0" peft accelerate bitsandbytes
   !pip install -q fastapi uvicorn nest_asyncio pyyaml
   print(" Done installing dependencies")
   ```

   **Cell 2 — Giải nén zip Lab 2**:
   ```python
   import os, shutil
   zip_path = "/content/banking-intent-unsloth.zip"
   if os.path.exists("/content/banking-intent-unsloth"):
       shutil.rmtree("/content/banking-intent-unsloth")
   !unzip -oq "{zip_path}" -d /content/
   !ls /content/banking-intent-unsloth | head -20
   ```

   **Cell 3 — Sửa config + load model** (~60 giây):
   ```python
   import yaml, sys
   cfg_path = "/content/banking-intent-unsloth/configs/inference.yaml"
   with open(cfg_path) as f: cfg = yaml.safe_load(f)
   cfg["model"]["checkpoint_dir"] = "/content/banking-intent-unsloth"
   with open(cfg_path, "w") as f: yaml.safe_dump(cfg, f)

   sys.path.insert(0, "/content/banking-intent-unsloth")
   from scripts.inference import IntentClassification
   classifier = IntentClassification(cfg_path)
   print("Test:", classifier("How do I activate my new card?"))
   ```

   **Cell 4 — Wrap classifier thành FastAPI** (port 8000):
   ```python
   from fastapi import FastAPI
   from pydantic import BaseModel
   import uvicorn, threading, nest_asyncio, time
   nest_asyncio.apply()

   LABELS = [
       "activate_my_card", "age_limit", "apple_pay_or_google_pay",
       "atm_support", "automatic_top_up",
       "balance_not_updated_after_bank_transfer",
       "balance_not_updated_after_cheque_or_cash_deposit",
       "beneficiary_not_allowed", "cancel_transfer", "card_about_to_expire",
   ]
   app = FastAPI()

   class Req(BaseModel):
       text: str

   @app.get("/health")
   def health(): return {"status":"ok","labels":LABELS}

   @app.post("/predict")
   def predict(req: Req):
       label = classifier(req.text)
       return {"intent": label,
               "confidence": 0.95 if label in LABELS else 0.30,
               "raw_output": label}

   threading.Thread(
       target=lambda: uvicorn.run(app, host="0.0.0.0", port=8000, log_level="warning"),
       daemon=True,
   ).start()
   time.sleep(3)
   print(" Intent server running on 0.0.0.0:8000")
   ```

   **Cell 5 — Mở Pinggy tunnel cho port 8000**:
   ```python
   import subprocess, threading, time
   def run_tunnel():
       cmd = ["ssh","-p","443",
              "-o","StrictHostKeyChecking=no",
              "-o","ServerAliveInterval=30",
              "-R","0:localhost:8000","a.pinggy.io"]
       p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, bufsize=1)
       for line in iter(p.stdout.readline, ""): print(line, end="")
   threading.Thread(target=run_tunnel, daemon=True).start()
   time.sleep(15)
   ```
   Scroll output lên tìm dòng `https://xxxxx-xx-xx-xx.run.pinggy-free.link` →
   đây là `INTENT_SERVER_URL`.

### 4.4. Bước 3 — Chạy app FastAPI ở local

```bash
git clone <your-repo-url>
cd banking-agentic

python -m venv .venv
.venv\Scripts\activate              # Windows
# source .venv/bin/activate         # macOS/Linux

pip install -r requirements.txt

copy .env.example .env              # Windows
# cp .env.example .env              # macOS/Linux
```

Mở `.env` bằng Notepad/VSCode, dán **2 URL Pinggy** vừa lấy được:
```
OLLAMA_BASE_URL=https://<URL-Colab-1>.run.pinggy-free.link
INTENT_SERVER_URL=https://<URL-Colab-2>.run.pinggy-free.link
```

Khởi động app:
```bash
python run.py
```

Mong đợi:
```
INFO:     Uvicorn running on http://0.0.0.0:8080 (Press CTRL+C to quit)
```

### 4.5. Bước 4 — Test pipeline

**Cách 1 — CLI (xem trace text-only, hợp để quay video):**
```bash
python test_pipeline.py --idx 0          # case "activate card" → send_reply
python test_pipeline.py --idx 2          # case "stolen card"   → escalate
python test_pipeline.py                  # chạy hết 10 examples
python test_pipeline.py --message "How do I add Apple Pay?"
```

**Cách 2 — Swagger UI:**
Mở `http://localhost:8080/docs`, click `POST /process` → **Try it out** →
sửa request body:
```json
{"message": "How do I activate my new card?", "customer_id": "DEMO-001"}
```
→ **Execute** → kéo xuống xem response.

**Cách 3 — curl:**
```bash
curl -X POST http://localhost:8080/process ^
  -H "Content-Type: application/json" ^
  -d "{\"message\":\"My transfer is still pending after 3 hours.\"}"
```

### 4.6. (Tuỳ chọn) Mode local — không cần Colab #2

Nếu máy bạn có GPU và đã cài Unsloth, có thể bỏ qua Colab #2 bằng cách load model
Lab 2 trực tiếp:
```env
INTENT_MODE=local
INTENT_CONFIG_PATH=banking-intent-unsloth/configs/inference.yaml
```
Đặt thư mục `banking-intent-unsloth/` cùng cấp `run.py`.

## 5. Workflow chi tiết — input/output từng node

| Node | Input | Output | Logic chính |
|---|---|---|---|
| **Intent** | `message` | `intent`, `confidence`, `raw_output` | HTTP `POST /predict` → Colab #2 (hoặc `IntentClassification.__call__` nếu local) |
| **Priority** | `message`, `intent` | `level ∈ {low, medium, high}`, `reason`, `matched_keywords` | Bắt từ khoá rủi ro (`fraud`, `stolen`, `unauthorized`, `urgent`,…) + tra bảng intent rủi ro + bump up nếu confidence thấp |
| **Policy** | `intent` | `title`, `snippet`, `found` | Tra `POLICIES` dict trong `policies.py`; fallback `General Banking Support` nếu không có |
| **Draft** | `message`, `intent`, `priority`, `policy` | `draft_reply`, `missing_information[]`, `suggested_action` | Gọi `gpt-oss:20b` qua Ollama với system prompt yêu cầu trả JSON, ép `format: "json"` |
| **Validation** | `draft`, `intent`, `policy` | `is_valid`, `issues[]`, `confidence_ok`, `length_ok`, `grounded_in_policy` | (1) intent confidence ≥ 0.6, (2) draft ≥ 30 ký tự, (3) draft chia sẻ ít nhất 1 cụm 4-gram với policy snippet, (4) policy phải tìm thấy |
| **Router** | tất cả node trên | `decision`, `final_message` | (1) priority=high → **escalate**, (2) validation fail nghiêm trọng → **escalate**, (3) draft thiếu info → **ask_for_info**, (4) ok → **send_reply** |

## 6. Ví dụ output thực tế

### Case 1 — "activate card" → send_reply

Input: *"How do I activate my new debit card I just received?"*

```
======================================================================
DECISION : send_reply
INTENT   : activate_my_card (conf=0.95)
PRIORITY : medium — intent 'activate_my_card' is medium-risk
POLICY   : Card Activation Policy
VALID    : True  issues=[]
----------------------------------------------------------------------
FINAL MESSAGE:
To activate your new debit card, you can use our mobile app by going to
Card → Activate, call our 24/7 hotline at 1900-xxxx, or visit any ATM
and use your PIN. Activation usually takes fewer than 5 minutes once
the request is confirmed.
======================================================================
```

→ Lab 2 model phân loại đúng intent với confidence 0.95.
→ gpt-oss-20b sinh draft **bám sát policy snippet** (validation grounding pass).
→ Priority chỉ ở mức `medium` (intent thuộc nhóm medium-risk theo bảng quy ước).
→ Router quyết định gửi reply trực tiếp.

### Case 2 — "stolen card" → escalate

Input: *"URGENT! I think my card has been stolen and someone is making unauthorized
transactions. Please block it immediately!"*

```
======================================================================
DECISION : escalate
INTENT   : activate_my_card (conf=0.95)
PRIORITY : high — high-risk keywords: stolen, unauthorized, urgent, immediately
POLICY   : Card Activation Policy
----------------------------------------------------------------------
FINAL MESSAGE:
Your case has been flagged as high priority and has been transferred to
our human support team. They will contact you shortly.
======================================================================
```

→ Tin nhắn này không có nhãn tương ứng trong 10 nhãn của Lab 2 (model chỉ biết
   `activate_my_card`,…, không biết "stolen/fraud"), nhưng:
→ **Priority Node bắt được 4 từ khoá rủi ro** → đánh dấu `high`.
→ **Router** thấy priority=high → escalate ngay, **không gọi gpt-oss** sinh draft (tiết
   kiệm tài nguyên).
→ Đây minh hoạ sức mạnh của thiết kế **layered defense**: intent có thể sai, nhưng
   priority + router vẫn bảo vệ khỏi các case rủi ro.

## 7. Demo video

**Link**: <https://drive.google.com/file/d/1TstBYFHCpXz1RnENuQJaK7q-3MY1gUpO/view?usp=drive_link>

Video (2–6 phút) trình bày:
- Setup 2 Colab (Ollama + Intent server) đang chạy với URL Pinggy.
- Nội dung từng cell trong 2 notebook.
- Cấu trúc source code của app local.
- Chạy `python run.py` + test bằng `python test_pipeline.py` với các case đa dạng.
- Demo Swagger UI ở `http://localhost:8080/docs`.
- Output từng node: intent, priority, policy, draft, validation, router.
- Quyết định cuối cùng cho mỗi case: `send_reply`, `escalate`.

## 8. Ghi chú & lưu ý vận hành

- **Pinggy free chỉ giữ phiên 60 phút** → sau đó URL đổi, phải mở lại tunnel
  (chạy lại Cell 5 ở Colab #2, mở lại terminal SSH ở Colab #1) → cập nhật `.env` →
  restart `python run.py`.
- **Colab Free idle ~30 phút** sẽ disconnect runtime → mất model trong RAM, phải chạy
  lại từ Cell 1. Khi quay video nên giữ tab active liên tục.
- **`gpt-oss:20b` ở 4-bit mxfp4 cần ~13 GB VRAM**, T4 (15 GB) chỉ vừa đủ. Nếu OOM thì
  thay bằng model nhẹ hơn trong `.env`:
  ```
  OLLAMA_MODEL=qwen2.5:7b-instruct
  ```
- Mỗi request `/process` mất ~15-30 giây vì gpt-oss-20b qua Pinggy hơi chậm. Đa số thời
  gian là draft node (5 node còn lại tổng chỉ ~1 giây).
- File `.env` chứa URL Pinggy private → đã được liệt kê trong `.gitignore`, **không
  commit lên GitHub**.

## 9. Tài liệu tham khảo

- [BANKING77 dataset](https://github.com/PolyAI-LDN/task-specific-datasets/tree/master/banking_data)
- [Unsloth fine-tuning guide](https://docs.unsloth.ai)
- [Ollama documentation](https://github.com/ollama/ollama)
- [Pinggy SSH tunnels](https://pinggy.io)
- [FastAPI](https://fastapi.tiangolo.com)
- [gpt-oss-20b model card](https://ollama.com/library/gpt-oss)

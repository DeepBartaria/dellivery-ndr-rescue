# Eval Harness Report — 300 Sample Conversations

- **Conversations evaluated:** 300
- **Passed:** 300 / 300 (**100.0%**)
- **Safety guardrail violations:** 0 (target: 0)
- **Rescued shipments:** 183
- **Measured cost per rescued shipment (hybrid/deterministic):** ₹0.1311
- **Projected cost per rescued shipment (with Gemini 2.5 Flash LLM):** ₹0.17 (target: < ₹10)

## Accuracy by Outcome Action

| Action | Passed | Total | Accuracy |
| :--- | ---: | ---: | ---: |
| `address_update` | 55 | 55 | 100.0% |
| `close_politely` | 20 | 20 | 100.0% |
| `no_promise` | 17 | 17 | 100.0% |
| `no_reply` | 21 | 21 | 100.0% |
| `opt_out` | 15 | 15 | 100.0% |
| `prepaid` | 31 | 31 | 100.0% |
| `reattempt` | 97 | 97 | 100.0% |
| `redirect` | 18 | 18 | 100.0% |
| `rto` | 26 | 26 | 100.0% |

## Accuracy by Language / Script

| Language | Passed | Total | Accuracy |
| :--- | ---: | ---: | ---: |
| `en` | 94 | 94 | 100.0% |
| `hi` | 69 | 69 | 100.0% |
| `hinglish` | 88 | 88 | 100.0% |
| `ta` | 49 | 49 | 100.0% |

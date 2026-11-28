# packages/contracts

Canonical owner: **Zeynep**. Diğer ekipler read-only kullanır; değişiklik talebi worklog'a yazılır.

Kaynak gerçeklik: `services/api/app/models.py` (Pydantic v2, `extra="forbid"`).
Bu klasördeki her şey ondan üretilir veya onunla test edilir.

| Yol | İçerik | Kim kullanır |
|---|---|---|
| `fixtures/*.json` | Kilitli kontrat örnekleri (Ece demo başlangıç/son durum, tüm endpoint request/response'ları) | Zilan mock'ları, Semra test fixture'ları, Gizem seed doğrulaması |
| `schemas/contracts.schema.json` | Tüm modellerin JSON Schema'sı (`x-known-misconceptions` dahil) | Semra structured output, Gizem validation |
| `openapi.json` | FastAPI OpenAPI dokümanı | Herkes |
| `generated/contracts.ts` | Frontend TypeScript tipleri | Zilan (`apps/web/src/types/generated.ts` buradan kopyalanır/üretilir) |

**Generated dosyaları elle düzenlemeyin.** Yeniden üretim (repo kökünden):

```bash
services/api/.venv/Scripts/python packages/contracts/scripts/export_contracts.py        # yaz
services/api/.venv/Scripts/python packages/contracts/scripts/export_contracts.py --check # CI: stale ise exit 1
```

Python'dan kullanım:

```python
from app.models import StudentTwin, LearningEvidence, KNOWN_MISCONCEPTIONS
twin = StudentTwin.model_validate_json(raw)  # bilinmeyen alan -> ValidationError
```

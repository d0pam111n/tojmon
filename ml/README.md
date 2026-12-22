# ML (Tojmon)

Пайплайн подготовки таджикского корпуса, обучения, оценки и запуска локального API-сервера для восстановления таджикских букв (`ғ, ӣ, қ, ӯ, ҳ, ҷ`).

## Основные скрипты

- `parse_raw.py` — рекурсивный парсер книг и учебников из `ml/raw/` с декодерами устаревших шрифтовых кодировок.
- `scrape_tajik_sites.py` — сбор современных таджикских веб-текстов.
- `build_dataset.py` — строгая очистка, фильтрация артефактов и сборка `ml/data/{train,val,test}.jsonl`.
- `prepare_train.py` — формирование сбалансированной выборки и отложенного `ml/data/test_eval.jsonl` (`238` примеров).
- `prepare_all.py` — подготовка полного датасета `ml/data/train_all.jsonl` (`263 353` примера).
- `train_gemma.py` — полное BF16 дообучение `google/gemma-3-270m` (`ml/outputs/gemma3-270m-full`).
- `eval_gemma.py` — оценка Gemma на `test_eval.jsonl` (Exact Match, CER, Micro/Macro F1).
- `train_qlora.py` / `eval_model.py` — эксперимент QLoRA и оценка `unsloth/Qwen2.5-3B-Instruct-bnb-4bit`.
- `doc_converter.py` — обработка `.docx`, `.pptx`, `.pdf`, `.txt` с сохранением форматирования.
- `server.py` — локальный FastAPI-сервер (`127.0.0.1:8000`) на базе `ml/outputs/gemma3-270m-full`.

## Запуск сервера

```bash
HF_HUB_OFFLINE=1 ml/.venv/bin/python -u ml/server.py
```

## Повторное обучение Gemma-3-270M

```bash
HF_HUB_OFFLINE=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
  ml/.venv/bin/python -u ml/train_gemma.py \
  --model-id google/gemma-3-270m \
  --train-file ml/data/train_all.jsonl \
  --val-file ml/data/val.jsonl \
  --output-dir ml/outputs/gemma3-270m-full \
  --batch-size 4 --grad-accum 8 --max-length 256 --epochs 1.0 --val-limit 400 --lr 6e-5
```

*(Веса, сырые PDF и датасеты не коммитятся в Git; финальная модель продублирована в приватном репозитории Hugging Face `SaidAmirchik/tojmon` в подпапке `gemma/`.)*

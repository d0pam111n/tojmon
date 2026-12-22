#!/usr/bin/env python3
"""
Download unsloth/Qwen2.5-3B-Instruct-bnb-4bit and run a quick Tajik baseline test.
"""

from __future__ import annotations

import time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = "unsloth/Qwen2.5-3B-Instruct-bnb-4bit"

SYSTEM_PROMPT = (
    "Ты восстанавливаешь таджикский текст, набранный в русской раскладке. "
    "Заменяй только спорные буквы там, где ты уверен: "
    "г→ғ, и→ӣ, к→қ, у→ӯ, х→ҳ, ч→ҷ (и заглавные). "
    "Русские слова, числа, имена и пунктуацию сохраняй без изменений. "
    "Верни только исправленный текст без пояснений и кавычек."
)

TESTS = [
    (
        "Салом, дустам! Имруз дар боги шахри Душанбе вомехурем. Чи кадар хавои гарм аст ва кудаки ба ёдам мерасад. Огози кор хуб гузашт, чавоби саволхоро пагохи мефиристам.",
        "Салом, дӯстам! Имрӯз дар боғи шаҳри Душанбе вомехӯрем. Чӣ қадар ҳавои гарм аст ва кӯдакӣ ба ёдам мерасад. Оғози кор хуб гузашт, ҷавоби саволҳоро пагоҳӣ мефиристам.",
    ),
    (
        "Омузгори чавон барои хонандагон китоби точики овард. Дар ин мавзуъ андешаи ганиву чолиб ва далелхои дакик хаст. Мо хамеша вакти холиро барои омузиш истифода мебарем.",
        "Омӯзгори ҷавон барои хонандагон китоби тоҷикӣ овард. Дар ин мавзӯъ андешаи ғаниву ҷолиб ва далелҳои дақиқ ҳаст. Мо ҳамеша вақти холиро барои омӯзиш истифода мебарем.",
    ),
    (
        "Сегодня мы обсудили проект, ва пагох ба шахр меравем. В целом всё хорошо.",
        "Сегодня мы обсудили проект, ва пагоҳ ба шаҳр меравем. В целом всё хорошо.",
    ),
]


def main() -> None:
    print(f"CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    print(f"\nDownloading/loading {MODEL_ID} ...")
    t0 = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        device_map="auto",
        torch_dtype="auto",
    )
    model.eval()
    print(f"Loaded in {time.perf_counter() - t0:.2f}s")

    if torch.cuda.is_available():
        vram_mb = torch.cuda.memory_allocated() / (1024 ** 2)
        print(f"VRAM allocated: {vram_mb:.0f} MiB")

    for i, (inp, expected) in enumerate(TESTS, 1):
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": inp},
        ]
        prompt = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        encoded = tokenizer(prompt, return_tensors="pt").to(model.device)
        t1 = time.perf_counter()
        with torch.inference_mode():
            out = model.generate(
                **encoded,
                max_new_tokens=256,
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id,
            )
        dt = time.perf_counter() - t1
        pred = tokenizer.decode(
            out[0][encoded["input_ids"].shape[1]:], skip_special_tokens=True
        ).strip()

        print(f"\n--- Test {i} ({dt:.2f}s) ---")
        print(f"IN : {inp}")
        print(f"OUT: {pred}")
        print(f"EXP: {expected}")
        print(f"Exact match: {pred == expected}")


if __name__ == "__main__":
    main()

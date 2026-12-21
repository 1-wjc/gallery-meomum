"""ai.py : 전시를 만들 때의 AI 호출 — 시간 제한, 형식 확인, 한 번 더 시도, AiLog 기록을 함께 맡는다

사용 예시:
    from exhibitions.ai import ask_json
    ask_json(AiLog.Feature.TITLE, prompt, is_valid=lambda r: bool(r.get('title')), to_log=lambda r: r['title'])
"""

import os
import time
from contextlib import contextmanager
from contextvars import ContextVar

from openai import OpenAIError

from artworks.llm import embed_texts, parse_json, run_llm
from .models import AiLog

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

TIMEOUT = 10   # 호출 1번을 기다리는 시간(초). 보통 2~4초 -> 전시 생성 20초 안 (NF05)
TRIES = 2      # 실패하거나 형식이 틀리면 한 번 더
# 프롬프트에 마음 입력 원문이 들어가는 기능 -> 프롬프트를 로그에 남기지 않는다 (NF01)
PRIVATE_FEATURES = {AiLog.Feature.INTERPRET, AiLog.Feature.SELECT}


# collect_logs() 블록 안에서 남긴 로그 id 를 담는 목록. 블록 밖에서는 None -> 모으지 않는다
_collected_ids = ContextVar('collected_ai_log_ids', default=None)


class AiError(Exception):
    """AI 응답을 끝내 받지 못했다 -> 전시 생성 API 가 503 과 시연용 전시로 안내한다"""


def save_log(feature, model, start, ok, prompt=None, response='', tokens=None, exhibition=None):
    """AI 호출 1번을 AiLog 에 남긴다"""
    log = AiLog.objects.create(
        exhibition=exhibition,
        feature=feature,
        model=model,
        prompt=prompt,
        response=response,
        tokens_used=tokens,
        latency_ms=int((time.monotonic() - start) * 1000),
        status=AiLog.Status.SUCCESS if ok else AiLog.Status.FAIL,
    )
    ids = _collected_ids.get()
    if ids is not None:
        ids.append(log.pk)


@contextmanager
def collect_logs():
    """블록 안에서 남긴 AiLog 의 id 목록을 돌려준다 -> 전시를 저장한 뒤 그 전시에 연결한다"""
    # 전시는 AI 호출이 모두 끝난 뒤에야 만들어진다. 시각으로 찾으면 같은 때 들어온 다른 요청의 로그가 섞인다 -> 요청마다 따로 모은다
    ids = []
    token = _collected_ids.set(ids)
    try:
        yield ids
    finally:
        _collected_ids.reset(token)


def ask_json(feature, prompt, is_valid, to_log, exhibition=None):
    """LLM 에 물어 is_valid 를 통과한 JSON(dict)을 돌려준다. 끝내 실패하면 AiError. to_log 는 로그에 남길 응답 요약, exhibition 은 로그에 연결할 전시"""
    for _ in range(TRIES):
        start = time.monotonic()
        result, tokens, reason = None, None, '형식 오류'
        try:
            text, tokens = run_llm(prompt, timeout=TIMEOUT)
            result = parse_json(text)
        except OpenAIError as err:
            reason = type(err).__name__   # 오류 내용에는 요청이 섞일 수 있어 종류만 남긴다
        ok = isinstance(result, dict) and is_valid(result)
        save_log(
            feature, os.getenv('CHAT_MODEL'), start, ok,
            prompt=None if feature in PRIVATE_FEATURES else prompt,
            response=to_log(result) if ok else reason,
            tokens=tokens,
            exhibition=exhibition,
        )
        if ok:
            return result
    raise AiError(feature)


def embed(texts):
    """문장 목록을 한 번에 임베딩해 벡터 목록을 같은 순서로 돌려준다. 끝내 실패하면 AiError"""
    for _ in range(TRIES):
        start = time.monotonic()
        vectors, reason = None, ''
        try:
            vectors = embed_texts(texts, timeout=TIMEOUT)
        except OpenAIError as err:
            reason = type(err).__name__
        save_log(AiLog.Feature.EMBED, os.getenv('EMBED_MODEL'), start, vectors is not None, response=reason)
        if vectors is not None:
            return vectors
    raise AiError(AiLog.Feature.EMBED)

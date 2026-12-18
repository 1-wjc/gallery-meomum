"""llm.py : SSAFY GMS(OpenAI 호환) 호출을 한곳에 모은다 — .env 를 읽고 GMS 를 부르는 코드는 이 파일에만 둔다

사용 예시:
    from artworks.llm import run_llm, parse_json, embed_texts
    text, tokens = run_llm('프롬프트', image_url='data:image/jpeg;base64,...')
    vectors = embed_texts(['document 1', 'document 2'])
"""

import json
import os

from openai import OpenAI

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

EMBED_BATCH_SIZE = 100   # 임베딩 요청 1번에 보내는 문서 수


def get_client(timeout=None):
    """GMS 주소로 OpenAI 클라이언트를 만든다. timeout(초)을 주면 그 안에 답이 없을 때 바로 실패한다"""
    # SDK 는 기본으로 10분까지 기다리고 2번 더 시도한다 -> 사용자가 기다리는 호출은 timeout 을 주고 재시도는 부르는 쪽이 정한다
    options = {'timeout': timeout, 'max_retries': 0} if timeout else {}
    # GMS 는 OpenAI 와 같은 요청 형식 -> 주소(base_url)만 GMS 로 지정
    return OpenAI(api_key=os.getenv('GMS_KEY'), base_url=os.getenv('GMS_BASE_URL'), **options)


def run_llm(prompt, image_url=None, reasoning='low', model=None, timeout=None):
    """프롬프트(와 이미지 data URL)를 LLM 에 보내 (응답 텍스트, 사용 토큰 수) 를 돌려준다. model 을 주지 않으면 .env 의 CHAT_MODEL"""
    content = [{'type': 'input_text', 'text': prompt}]
    if image_url:
        content.append({'type': 'input_image', 'image_url': image_url})
    # 추론 모델은 출력 토큰 대부분이 추론 -> 짧은 판단은 low 로 시간을 줄인다. 추론이 없는 모델(gpt-4.1 등)은 reasoning=None
    options = {'reasoning': {'effort': reasoning}} if reasoning else {}
    response = get_client(timeout).responses.create(
        model=model or os.getenv('CHAT_MODEL'),
        input=[{'role': 'user', 'content': content}],
        **options,
    )
    return response.output_text, response.usage.total_tokens


def parse_json(text):
    """응답 텍스트에서 코드블록(```json)을 벗겨 JSON 으로 읽는다. 실패하면 None"""
    text = (text or '').strip().removeprefix('```json').removeprefix('```').removesuffix('```').strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def embed_texts(texts, timeout=None):
    """문서 목록을 EMBED_BATCH_SIZE 개씩 묶어 임베딩하고 벡터 목록을 같은 순서로 돌려준다"""
    client = get_client(timeout)
    vectors = []
    for start in range(0, len(texts), EMBED_BATCH_SIZE):
        response = client.embeddings.create(
            model=os.getenv('EMBED_MODEL'),
            input=texts[start:start + EMBED_BATCH_SIZE],
            encoding_format='float',
        )
        vectors += [item.embedding for item in sorted(response.data, key=lambda d: d.index)]
    return vectors

# archive

현재 실행 경로(`scripts/`, `aidlc_exp/`)에 필요하지 않지만 다시 쓸 수 있는 도구.

| 파일 | 내용 |
| --- | --- |
| `lb_proxy.py`, `test_lb_proxy.py` | 여러 OpenAI 호환 서버 앞에 두는 프록시. 대화 단위로 서버를 고정해 prefix cache를 살리고(session affinity), 새 대화는 KV cache 부하가 가장 작은 서버로, 한 서버에 요청이 몰리면 대화를 옮긴다. 서버마다 용량 가중치(`URL=W`). agent 모델을 여러 vLLM 서버로 나눠 평가할 때 쓴다(서버가 하나면 `AIDLC_BASE_URL`에 바로 준다). 실행: `python recipe/eval/aidlc/archive/lb_proxy.py --listen 127.0.0.1:18001 --upstream http://127.0.0.1:8201 ...`, 테스트: `python -m pytest -q recipe/eval/aidlc/archive` |

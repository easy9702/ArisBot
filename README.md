# AIAssistant

- uv 세팅 참고 : https://wikidocs.net/287359
  - 프로젝트 의존성 추가 : `uv add {lib_name}`


- 실행 : `uv run serving_ktalk.py`


## Description

- Last update : 2026.01.19

- 개요
  - [카카오톡 채널의 챗봇](https://wikidocs.net/280514) 인터페이스를 기반으로 구현된 인공지능 챗봇 시스템
    - RAG 챗봇 기능을 구현. 2025.12.17 기준의 [나무위키 - 분류:블루아카이브](https://namu.wiki/w/%EB%B6%84%EB%A5%98:%EB%B8%94%EB%A3%A8%20%EC%95%84%EC%B9%B4%EC%9D%B4%EB%B8%8C)의 모든 문서를 스크랩 및 파싱하여 FAISS를 이용한 vector DB 형태로 구축.
      - RAG 검색은 항상 수행하는데, 현재 질문이 *블루아카 테마 질문인지*를 LLM 기반 router가 배경지식 없이 구분 가능할지 검증이 되지 않았기 때문. 따라서 시맨틱 검색은 항상 수행. 즉, 라우팅 단계부터 도메인 지식을 요구함...
        - (블아 테마 질문) 나기사는 어디 쓰여?
        - (블아 테마 아닌 질문) 푸리나 스킬셋 및 추천 조합
    - 답변 시 아리스의 스타일로 답변.
      - Style description 컨텍스트를 로드하여 시스템 프롬프트에 포함.
      - [JRPG 스크립트](https://cour89.com/dq2/messages/)를 LLM 번역 및 청킹하여 말투 생성 시에 시맨틱 검색하여 참고 컨텍스트로 주입.
- 구현 특징
  - 폴벡 옵션을 수행해야 하기 때문에, mcp router의 분기(5초 미만 소요)에 따라 폴백 메시지를 먼저 전달 후 1분 이내에 최종 메시지 전달.
  - 임베딩, MCP 분기, 생성에 모두 `gemini-2.5-flash` 모델을 API로 사용.
    - API 비용 및 서버를 켜놓아야 하는 이슈로 기본적으로 챗봇은 꺼놓음.
    - (언제가 될진 모르겠으나) 로컬 추론 환경이 갖춰지면 최소한 임베딩 모델 및 라우터 모델 테스트는 진행하여 교체 예정. 나무위키 임베딩 한번 업데이트 하면 2달러씩 빠짐...
- 서버 연결
  - uvicorn 으로 python 챗봇 서버 띄우기
  - 개인 도메인과 로컬 서버를 cloudflare로 연결하여 카톡 서버 요청을 수신.
- 과거 테스트 내역
  - LangGraph를 활용한 시스템 구축을 시도했으나, 폴백 옵션을 추후 유동적으로 조절하기 힘들 것으로 판단하여 드랍. 간단한 에이전트는 굳이 LangGraph를 쓸 필요 없음.

### Todo list
- [ ] [mem0ai](https://github.com/mem0ai/mem0) 를 활용한 개인 메모리 관리
- [ ] VectorDB 변경 조사 (mem0ai도 faiss를 지원하긴 함)
- [ ] 폴백 5초 제한을 고려한 시스템 재설계. UX 측면에서, 항상 폴백 메시지를 받는게 좋지는 않음.
- [ ] 로컬 추론 서버 고민...


# Dev in local

- 개발용 임시 cloudflare 주소 받는 법
  - `cloudflared tunnel --url http://localhost:3325`
- 일단 서버 올리는 법
  - `uv run serving_ktalk.py`



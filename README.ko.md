# llm-reasoning-probe

여러 LLM에게 같은 "함정" 추론 문제를 여러 번 물어보고, 답을 코드로 자동 채점해서 정답률 리포트를 만드는 작은 CLI 도구입니다.

[English README](README.md)

## 만든 이유

LLM은 어려워 보이는 문제는 잘 풀면서 *9.9와 9.11 중 뭐가 더 큰지*, *strawberry에 r이 몇 개인지* 같은 쉬운 문제는 틀리기도 합니다. AI 기초 수업에서 이런 예시를 처음 접했는데, 채팅창에서 한 번씩 물어보는 것만으로는 그 모델이 얼마나 **안정적으로** 맞히는지 알 수 없었습니다.

그래서 이 도구는 다음과 같이 동작합니다.

- 문제마다 **N번 반복**해서 묻고(기본 3회), 한 번의 정답 여부가 아니라 정답률을 보여줍니다
- 다른 LLM에게 채점을 맡기지 않고 **규칙 기반 코드로 채점**합니다
- OpenAI, Azure OpenAI, Anthropic 모델을 **나란히 비교**합니다
- mock 모델로 **API 키 없이도** 전체 파이프라인을 실행할 수 있습니다

## 문제 구성

| ID | 테스트 내용 | 채점 방식 |
|---|---|---|
| `decimal-compare` | 9.9 vs 9.11 | 숫자 일치 |
| `strawberry-count` | strawberry의 r 개수 | 숫자 일치 |
| `strawberry-vs-cherry` | r이 더 많은 단어 | 허용 답안 목록 |
| `horse-thief` | 말 도둑 추격 문제 (≈ 238.2리) | 숫자, 오차 ±0.1 |
| `car-wash` | 50m 거리 세차장에 걸어갈까, 차로 갈까 | 두 선택지 중 하나 |
| `water-jugs` | 12/7/5L 물통으로 6L 만들기 | **동작을 직접 시뮬레이션**해서 유효하고 최단인지 확인 |

물통 문제는 정답이 여러 형태로 나올 수 있어서, 모델이 쓴 절차를 파싱한 뒤 시뮬레이터로 실제로 재생합니다. BFS(너비 우선 탐색)로 구한 최소 횟수(10회)보다 길면 결과가 맞아도 오답으로 처리합니다.

모든 문제는 한국어와 영어 프롬프트가 있고(`--lang ko|en`), [`reasoning.yaml`](src/reasoning_probe/data/reasoning.yaml)에 문제만 추가하면 코드 수정 없이 늘릴 수 있습니다.

## 실험 결과: Azure OpenAI (2026년 12월)

한국어 프롬프트, 문제당 5회, 모델 기본 temperature로 실행했습니다. 실패 내역 전체는 [`examples/azure-results.md`](examples/azure-results.md)에 있습니다.

| 문제 | gpt-4o-mini | gpt-5-mini | gpt-5 |
|---|---|---|---|
| decimal-compare | ⚠️ 4/5 | ✅ 5/5 | ✅ 5/5 |
| strawberry-count | ⚠️ 4/5 | ✅ 5/5 | ✅ 5/5 |
| strawberry-vs-cherry | ✅ 5/5 | ✅ 5/5 | ✅ 5/5 |
| horse-thief | ❌ 0/5 | ⚠️ 4/5 | ✅ 5/5 |
| car-wash | ❌ 0/5 | ⚠️ 1/5 | ✅ 5/5 |
| water-jugs | ❌ 0/5 | ⚠️ 2/5 | ⚠️ 2/5 |
| **전체** | **43%** | **73%** | **90%** |

눈에 띈 점:

- **같은 문제도 답이 매번 다릅니다.** gpt-4o-mini는 말 도둑 문제에 159, 55.6, 260.6으로 답했습니다. 이전 3회 실행에서는 9.9 vs 9.11을 전부 틀렸는데, 이번 실행에서는 5번 중 4번 맞혔습니다.
- **산수보다 상식 문제가 더 어려웠습니다.** 세차장 문제에서 gpt-4o-mini는 5번 모두, gpt-5-mini는 5번 중 4번 "걸어가라"고 답했습니다. 차를 두고 가면 세차를 할 수 없습니다.
- **gpt-5-mini가 말 도둑 문제에서 한 번 틀린 답은 383.2**였습니다. 145 + 238.2로, 계산은 맞게 하고 "더 가야 하는 거리" 대신 전체 거리를 답한 것입니다.
- **물통 문제는 모든 모델이 어려워했습니다.** gpt-4o-mini는 유효한 절차를 한 번도 내지 못했습니다. 이전 실행에서는 8번째 동작까지 최적해와 같았는데, 9번째에 물을 채워야 할 자리에서 비워버렸습니다. gpt-5 계열은 각각 5번 중 2번 최단 10회 해법을 찾았습니다. 나머지는 유효하지만 더 길었거나(11회, 12회), **16,000 토큰을 2분 넘게 생각하는 데 다 쓰고 답을 내지 못했습니다** (gpt-5-mini 5번 중 1번, gpt-5 5번 중 3번). `jugs.py`의 BFS는 이 문제를 수 밀리초 만에 풉니다.

설정: 기본 실행은 `--max-tokens 4096`. gpt-5 두 모델의 물통 문제는 16,000으로 다시 실행해서 `reasoning-probe report`로 합쳤습니다.

## 실행 방법

```bash
pip install -e ".[all,dev]"

# API 키 없이 데모
reasoning-probe run -m mock:perfect mock:naive -n 2

# 실제 모델 (.env.example을 .env로 복사해서 키 입력)
reasoning-probe run -m openai:<모델명> azure:<배포명> anthropic:<모델명> -n 5
```

**무료 로컬 모델**: [Ollama](https://ollama.com)처럼 OpenAI 호환 서버라면 `openai` provider로 그대로 쓸 수 있습니다. API 키도 비용도 필요 없습니다.

```bash
export OPENAI_BASE_URL=http://localhost:11434/v1
export OPENAI_API_KEY=ollama
reasoning-probe run -m openai:<모델명> -n 5
```

특정 문제만 다시 실행한 뒤, 저장된 로그를 합쳐서 리포트를 다시 만들 수도 있습니다. 이때 API는 호출하지 않습니다.
```bash
reasoning-probe run -m azure:<배포명> --only water-jugs
reasoning-probe report results/run-A.jsonl results/run-B.jsonl -o examples/combined.md
```

결과는 `results/` 폴더에 Markdown 요약표(`.md`)와 시도별 원본 로그(`.jsonl`)로 저장됩니다.

## 구조와 설계 결정

- `providers.py`: 모든 모델을 `ask(prompt) -> str` 하나의 인터페이스로 통일했습니다. 필요한 SDK만 설치하면 되도록 import를 늦췄습니다.
- `runner.py`: API 호출 하나가 실패해도 전체 실행이 멈추지 않고 실패로 기록됩니다.
- `graders.py`: 마지막 `ANSWER:` 줄만 채점하기 때문에 모델은 자유롭게 풀이를 써도 됩니다.
- `jugs.py`: 물통 문제의 파서, 시뮬레이터, BFS 최적해 탐색을 담당합니다.
- 추론 모델(gpt-5)은 보이지 않는 "생각" 토큰도 출력 한도에서 씁니다. 한도가 4,096일 때 물통 문제에서 한도를 전부 써버려 빈 응답이 왔고, 처음에는 "ANSWER 줄 없음"으로 기록돼 모델이 틀린 것처럼 보였습니다. 지금은 `finish_reason == "length"`를 확인해서 이 경우를 오류로 따로 기록하고, 기본 한도를 16,000으로 늘렸습니다.
- GitHub Actions에서 테스트 41개, 린트, mock 모델 기반 end-to-end 실행이 자동으로 돌아갑니다.
